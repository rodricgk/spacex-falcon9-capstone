from pathlib import Path
import hashlib
import json
import math
import re
import sys
import platform
import sqlite3

from dash import Dash, Input, Output, dcc, html
import folium
from folium.plugins import MarkerCluster
import numpy as np
import pandas as pd
import plotly.express as px
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits

W = Path(__file__).resolve().parent
O = W / 'results'
O.mkdir(exist_ok=True)
sources = json.loads((W / 'manifest.json').read_text())
raw = json.loads((W / 'API_call_spacex_api.json').read_text())
normalized = pd.json_normalize(raw)
single = normalized[normalized.cores.map(len).eq(1) & normalized.payloads.map(len).eq(1)]
selected = single[
    single.rocket.eq('5e9d0d95eda69973a809d1ec')
    & single.date_utc.str[:10].le('2020-11-13')
].copy()
selected['Date'] = selected.date_utc.str[:10]
selected['SerialOutcome'] = selected.cores.map(lambda c: str(c[0]['landing_success']) + ' ' + str(c[0]['landing_type']))
d = pd.read_csv(W / 'dataset_part_1.csv', keep_default_na=True)
course_y = pd.read_csv(W / 'dataset_part_2.csv')
course_x = pd.read_csv(W / 'dataset_part_3.csv')
assert selected.Date.tolist() == d.Date.tolist()
assert selected.SerialOutcome.tolist() == d.Outcome.tolist()
d['Class'] = d.Outcome.str.startswith('True ').astype(int)
assert d.Class.equals(course_y.Class)
assert d.FlightNumber.equals(course_x.FlightNumber.astype(int))
d['Year'] = d.Date.str[:4]
d.to_csv(O/'falcon9_rebuilt_labels.csv', index=False)
def records(df):
    return json.loads(df.to_json(orient='records', double_precision=10))
def ag(df, key):
    return records(df.groupby(key, as_index=False).Class.agg(['size','sum','mean']).reset_index(drop=True))
eda = {'year':ag(d,'Year'), 'orbit':ag(d,'Orbit'), 'site':ag(d,'LaunchSite'),
       'points':records(d[['FlightNumber','PayloadMass','LaunchSite','Orbit','Class']]),
       'features':course_x.shape[1], 'class_counts':d.Class.value_counts().sort_index().tolist(),
       'payload_mean':d.PayloadMass.mean(), 'landing_pad_missing':int(d.LandingPad.isna().sum()),
       'dates':[d.Date.min(),d.Date.max()], 'outcomes':d.Outcome.value_counts().to_dict(),
       'max_payload':d.PayloadMass.max(), 'late':ag(d.assign(Period=np.where(d.Year<'2017','2010–2016','2017–2020')),'Period')}
sql = pd.read_csv(W/'Spacex-alt.csv').rename(columns={
    'Date':'date','Booster_Version':'booster','Launch_Site':'site','PAYLOAD_MASS__KG_':'mass',
    'Customer':'customer','Mission_Outcome':'mission','Landing _Outcome':'landing','Payload':'payload',
    'Time (UTC)':'time','Orbit':'orbit'})
for col in ('site','mission','landing','booster','customer'):
    sql[col] = sql[col].str.strip()
geo = pd.read_csv(W/'spacex_launch_geo.csv')
def date_key(year, time, booster, site):
    return (year,tuple(map(int,time.strip().split(':'))),re.sub(r'\s+',' ',booster.strip()),site.strip())
geo_dates = {}
for _, row in geo.iterrows():
    key = date_key(row.Date[:4],row['Time (UTC)'],row['Booster Version'],row['Launch Site'])
    geo_dates.setdefault(key,set()).add(row.Date)
date_changes = []
for index, row in sql.iterrows():
    dates = geo_dates.get(date_key(row.date[:4],row.time,row.booster,row.site),set())
    y0,m0,d0 = row.date.split('-')
    corrected = None
    if len(dates)==1 and m0!=d0 and f'{y0}-{d0}-{m0}' in dates:
        corrected = next(iter(dates))
    if row.payload.strip()=='CASSIOPE' and row.date=='2013-09-23':
        corrected = '2013-09-29' # Cross-checked against the API snapshot and historical article.
    if corrected:
        date_changes.append([row.payload,row.date,corrected])
        sql.at[index,'date'] = corrected
pd.DataFrame(date_changes,columns=['Payload','Original date','Corrected date']).to_csv(O/'sql_date_corrections.csv',index=False)
con = sqlite3.connect(':memory:')
sql.to_sql('flights', con, index=False)
queries = [
    ('Launch site','SELECT DISTINCT site FROM flights ORDER BY site'),
    ('Date, Launch site, Booster','SELECT date,site,booster FROM flights WHERE site LIKE "CCA%" ORDER BY date,time LIMIT 5'),
    ('NASA CRS mass (kg), Rows','SELECT SUM(mass),COUNT(*) FROM flights WHERE customer = "NASA (CRS)"'),
    ('Average mass (kg), Rows','SELECT ROUND(AVG(mass),2),COUNT(*) FROM flights WHERE booster LIKE "F9 v1.1%"'),
    ('First date, Booster','SELECT date,booster FROM flights WHERE landing="Success (ground pad)" ORDER BY date LIMIT 1'),
    ('Booster, Payload (kg)','SELECT DISTINCT booster,mass FROM flights WHERE landing="Success (drone ship)" AND mass>4000 AND mass<6000 ORDER BY mass,booster'),
    ('Mission outcome, Rows','SELECT mission,COUNT(*) AS n FROM flights GROUP BY mission ORDER BY n DESC,mission'),
    ('Booster, Maximum mass (kg)','SELECT DISTINCT booster,mass FROM flights WHERE mass=(SELECT MAX(mass) FROM flights) ORDER BY booster'),
    ('Date, Booster, Launch site, Landing outcome','SELECT date,booster,site,landing FROM flights WHERE date LIKE "2015-%" AND landing="Failure (drone ship)" ORDER BY date'),
    ('Landing outcome, Rows','SELECT landing,COUNT(*) AS n FROM flights WHERE date BETWEEN "2010-06-04" AND "2017-03-20" GROUP BY landing ORDER BY n DESC,landing'),
]
answers = [{'columns':cols.split(', '), 'query':q, 'rows':con.execute(q).fetchall()} for cols,q in queries]
landing_rate_sql = """WITH labeled AS (
  SELECT site, CASE WHEN landing LIKE 'Success%' THEN 1 ELSE 0 END AS ok
  FROM flights
), counts AS (
  SELECT site, SUM(ok) AS successful, COUNT(*) AS records FROM labeled GROUP BY site
  UNION ALL
  SELECT 'All sites', SUM(ok), COUNT(*) FROM labeled
)
SELECT site, successful, records,
       ROUND(100.0 * successful / records, 2) AS landing_success_rate_pct
FROM counts
ORDER BY (site = 'All sites'), landing_success_rate_pct DESC, site"""
landing_rates = [{'site':site,'successes':success,'records':records,'rate_pct':rate}
                 for site,success,records,rate in con.execute(landing_rate_sql)]
assert sum(row['records'] for row in landing_rates[:-1]) == landing_rates[-1]['records'] == len(sql)
assert sum(row['successes'] for row in landing_rates[:-1]) == landing_rates[-1]['successes']
(O/'queries.sql').write_text('\n\n'.join([*(q+';' for _,q in queries),
    '-- Landing success rate by site and overall. The denominator includes all records.',
    landing_rate_sql+';']), encoding='utf-8')
dash_data = pd.read_csv(W/'spacex_launch_dash.csv')
assert geo[['Flight Number','Launch Site','class']].equals(dash_data[['Flight Number','Launch Site','class']])
sites = geo.groupby('Launch Site').agg(Lat=('Lat','first'),Long=('Long','first'),size=('class','size'),success=('class','sum')).reset_index()
sites['rate'] = sites.success / sites['size']
center = [30,-100]
bounds = [[24,-124],[39,-76]]
success_color = '#126F68'
other_color = '#A64D3B'
def map_key(map_object, title, lines):
    from html import escape
    labels = '<br>'.join(escape(line) for line in lines)
    panel = ('<div style="position:fixed;bottom:27px;left:17px;z-index:9999;background:white;'
             'padding:12px 15px;border:1px solid #b9c7d8;border-radius:6px;'
             'font:14px/1.55 Arial;color:#18304b"><strong>'+escape(title)+'</strong><br>'+labels+'</div>')
    map_object.get_root().html.add_child(folium.Element(panel))

m = folium.Map(location=center,zoom_start=4)
m.fit_bounds(bounds)
for _,r in sites.iterrows():
    folium.CircleMarker([r.Lat,r.Long],radius=8,color='#1458A7',fill=True,
        tooltip=r['Launch Site']).add_to(m)
map_key(m,'Course launch site labels',sites['Launch Site'].tolist())
m.save(O/'folium_sites.html')
m = folium.Map(location=center,zoom_start=4)
m.fit_bounds(bounds)
cluster = MarkerCluster().add_to(m)
for _,r in geo.iterrows():
    folium.Marker([r.Lat,r.Long],tooltip=f"{r['Launch Site']} / Flight {r['Flight Number']} / Class {r['class']}",
        icon=folium.Icon(color='green' if r['class'] else 'red')).add_to(cluster)
map_key(m,'Landing outcome markers',['Green: Class 1','Red: Class 0','Open a cluster to inspect individual launches'])
m.save(O/'folium_outcomes.html')

def haversine(a,b):
    lat1,lon1 = map(math.radians,a)
    lat2,lon2 = map(math.radians,b)
    theta = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 6371.0088 * 2 * math.asin(math.sqrt(theta))
r = sites.loc[sites['Launch Site'].eq('CCAFS SLC-40')].iloc[0]
pad = (r.Lat,r.Long)
points = [
    ('Coastline',28.56409,-80.56806),
    ('Railway',28.57217,-80.58528),
    ('Highway',28.56385,-80.57088),
]
m = folium.Map(location=pad,zoom_start=15)
folium.Marker(pad,tooltip=folium.Tooltip('CCAFS SLC-40',permanent=True,direction='bottom',offset=(0,8))).add_to(m)
prox = []
for name,lat,lon in points:
    distance = haversine(pad,(lat,lon))
    prox.append({'label':name, 'lat':lat, 'lon':lon, 'km':distance})
    direction = {'Coastline':'right','Railway':'left','Highway':'top'}[name]
    folium.Marker([lat,lon],tooltip=folium.Tooltip(f'{name} / {distance:.2f} km',permanent=True,direction=direction)).add_to(m)
    folium.PolyLine([pad,(lat,lon)], tooltip=f'{distance:.2f} km').add_to(m)
m.fit_bounds([pad, *((a,b) for _,a,b in points)],padding=(115,85),max_zoom=16)
map_key(m,'Selected reference points',['Straight-line Haversine distance from CCAFS SLC-40'])
m.save(O/'folium_proximity.html')

site_names = sites['Launch Site'].tolist()
booster = 'Booster Version Category'
mass = 'Payload Mass (kg)'
def pie_fig(site):
    subset = dash_data[dash_data['Launch Site'].eq(site)]
    if site == 'All sites':
        counts = dash_data[dash_data['class'].eq(1)]['Launch Site'].value_counts().rename_axis('Site').reset_index(name='Count')
        fig=px.pie(counts,names='Site',values='Count',title='Share of successful records by site')
        return fig.update_traces(textinfo='percent+value').update_layout(height=430)
    counts = subset['class'].map({0:'Other',1:'Success'}).value_counts().rename_axis('Outcome').reset_index(name='Count')
    fig=px.pie(counts,names='Outcome',values='Count',title=f'Landing outcomes at {site}')
    return fig.update_traces(textinfo='percent+value').update_layout(height=430)
def scatter_fig(site, limits):
    subset = dash_data[dash_data[mass].between(*limits)]
    if site != 'All sites':
        subset = subset[subset['Launch Site'].eq(site)]
    fig=px.scatter(subset,x=mass,y='class',color=booster,hover_data=['Launch Site'],
        title=f'Payload vs. landing outcome ({len(subset)} records)',labels={'class':'Landing class'})
    fig.update_yaxes(tickvals=[0,1],range=[-.2,1.2])
    return fig.update_xaxes(range=[0,max_mass]).update_layout(height=415)
app = Dash(__name__)
max_mass = int(np.ceil(dash_data[mass].max()/1000)*1000)
app.layout = html.Main([
    html.H1('Falcon 9 landing outcomes',style={'margin':'0 0 12px','color':'#154580','fontSize':'30px'}),
    html.Label('Launch site',htmlFor='site',style={'fontWeight':'bold'}),
    dcc.Dropdown(id='site',options=['All sites',*site_names],value='All sites',clearable=False,
        style={'margin':'6px 0 12px','maxWidth':'420px'}),
    dcc.Tabs(id='view',value='outcomes',children=[
      dcc.Tab(label='Landing outcomes',value='outcomes'),dcc.Tab(label='Payload analysis',value='payload')]),
    html.Div(dcc.Graph(id='pie',config={'displayModeBar':False}),id='outcome-view'),
    html.Div([html.Label('Payload range (kg)',style={'fontWeight':'bold'}),
        dcc.RangeSlider(0,max_mass,100,id='payload',value=[0,max_mass],
            marks={i:f'{i:,}' for i in range(0,max_mass+1,1000)},
            tooltip={'always_visible':True,'placement':'bottom'},allowCross=False),
        dcc.Graph(id='scatter',config={'displayModeBar':False})],
        id='payload-view',style={'display':'none'})],
    style={'maxWidth':'1170px','margin':'16px auto','padding':'14px 32px','fontFamily':'Arial','color':'#172c46'})
app.callback(Output('pie','figure'),Input('site','value'))(pie_fig)
app.callback(Output('scatter','figure'),Input('site','value'),Input('payload','value'))(scatter_fig)
@app.callback(Output('outcome-view','style'),Output('payload-view','style'),Input('view','value'))
def show_view(view):
    hidden={'display':'none'}
    return ({},hidden) if view=='outcomes' else (hidden,{'paddingTop':'18px'})
test = app.server.test_client()
assert test.get('/_dash-layout').status_code == test.get('/_dash-dependencies').status_code == 200
def invoke(output, values):
    response = test.post('/_dash-update-component',json={'output':output+'.figure',
        'outputs':{'id':output,'property':'figure'},'changedPropIds':[values[-1][0]+'.'+values[-1][1]],
        'inputs':[{'id':i,'property':p,'value':v} for i,p,v in values],'state':[]})
    assert response.status_code == 200, response.get_data(as_text=True)
    return response
k = sites.loc[sites.rate.idxmax()]
assert invoke('pie',[('site','value','All sites')]).status_code == 200
assert invoke('pie',[('site','value',k['Launch Site'])]).status_code == 200
for limits in ([0,max_mass],[2000,5000]):
    invoke('scatter',[('site','value','All sites'),('payload','value',limits)])
all_pie = pie_fig('All sites').data[0]
best_pie = pie_fig(k['Launch Site']).data[0]
dash = {'rows':len(dash_data),'success':int(dash_data['class'].sum()),'best_site':k['Launch Site'],
        'sites':records(sites), 'all_pie':list(zip(all_pie.labels.tolist(),all_pie.values.tolist())),
        'best_pie':list(zip(best_pie.labels.tolist(),best_pie.values.tolist())),
        'full':records(dash_data[[mass,'class',booster]]),
        'filtered':records(dash_data.loc[dash_data[mass].between(2000,5000),[mass,'class',booster]]),
        'limits':[0,max_mass], 'cohort_dates':[geo.Date.min(),geo.Date.max()]}
assert len(dash['full'])==sum(len(trace.x) for trace in scatter_fig('All sites',[0,max_mass]).data)
assert len(dash['filtered'])==sum(len(trace.x) for trace in scatter_fig('All sites',[2000,5000]).data)
if '--dashboard' in sys.argv:
    app.run(host='127.0.0.1',port=8050,debug=False)
    raise SystemExit

def evaluate(x,y,train,test,features,seed=2):
    cv = StratifiedKFold(10)
    params = {
      'Logistic regression':(LogisticRegression(solver='lbfgs',max_iter=4000),
          {'logisticregression__C':[.01,.1,1]}),
      'Support vector machine':(SVC(),
          {'svc__kernel':['linear','rbf','poly','sigmoid'],'svc__C':np.logspace(-3,3,5),'svc__gamma':np.logspace(-3,3,5)}),
      'Decision tree':(DecisionTreeClassifier(random_state=seed),
          {'decisiontreeclassifier__criterion':['gini','entropy'],'decisiontreeclassifier__splitter':['best','random'],
           'decisiontreeclassifier__max_depth':range(1,10),'decisiontreeclassifier__min_samples_split':[2,5,10],
           'decisiontreeclassifier__min_samples_leaf':[1,2,4]}),
      'K-nearest neighbors':(KNeighborsClassifier(),
          {'kneighborsclassifier__n_neighbors':range(1,11),'kneighborsclassifier__algorithm':['auto','ball_tree','kd_tree','brute'],
           'kneighborsclassifier__p':[1,2]})
    }
    def metrics(name,pred,score=None,best=None):
        return {'model':name,'cv':score,'best':best,'test':accuracy_score(y.iloc[test],pred),
                'balanced':balanced_accuracy_score(y.iloc[test],pred),
                'cm':confusion_matrix(y.iloc[test],pred,labels=[0,1]).tolist(),
                'pred':pred.tolist()}
    output=[]
    with threadpool_limits(limits=1):
        for name,(model,grid) in params.items():
            search=GridSearchCV(make_pipeline(StandardScaler(),model),grid,scoring='accuracy',cv=cv,n_jobs=1)
            search.fit(x.iloc[train],y.iloc[train])
            output.append(metrics(name,search.predict(x.iloc[test]),search.best_score_,search.best_params_))
    dummy=DummyClassifier(strategy='most_frequent').fit(x.iloc[train],y.iloc[train])
    baseline=metrics('Majority baseline',dummy.predict(x.iloc[test]))
    winner=max(output,key=lambda m:m['cv'])
    return {'models':output, 'winner':winner, 'baseline':baseline,'train':len(train), 'test':len(test),
            'features':features,'actual':y.iloc[test].tolist(),'test_flights':d.FlightNumber.iloc[test].tolist()}

y = d.Class
train,test=train_test_split(np.arange(len(d)),test_size=.2,random_state=2)
ml=evaluate(course_x,y,train,test,course_x.shape[1])
# Prospective check uses chronological split and omits landing-pad, serial, and configuration fields.
launch_dates = pd.to_datetime(d['Date'], errors='raise')
if (len(d) != 90 or launch_dates.isna().any() or not launch_dates.is_monotonic_increasing
        or launch_dates.iloc[71] >= launch_dates.iloc[72]):
    raise ValueError("The chronological evaluation requires 72 earlier launches followed by 18 later launches.")
simple_cols = ['PayloadMass','Flights','Block','ReusedCount','Orbit','LaunchSite']
plain=d[simple_cols].copy()
# Convert exactly the categories known in the training cohort. Unseen test categories become all-zero.
for field in ['Orbit','LaunchSite']:
    plain[field]=pd.Categorical(plain[field], categories=sorted(plain[field].iloc[:72].unique()))
simple_x=pd.get_dummies(plain,columns=['Orbit','LaunchSite'],dtype=int)
prospective=evaluate(simple_x,y,np.arange(72),np.arange(72,90),simple_x.shape[1])
for results, indices in [(ml,train),(prospective,np.arange(72))]:
    majority = DummyClassifier(strategy='most_frequent')
    results['baseline']['cv'] = cross_val_score(
        majority, course_x.iloc[indices], y.iloc[indices],
        cv=StratifiedKFold(10), scoring='accuracy'
    ).mean()
def json_convert(v):
    if isinstance(v,np.generic): return v.item()
    raise TypeError(type(v).__name__)
hashes={n:hashlib.sha256((W/n).read_bytes()).hexdigest() for n in sources if (W/n).exists()}
out={'eda':eda,'api':{'rows':len(raw),'single':len(single),'falcon9':int(normalized.rocket.eq('5e9d0d95eda69973a809d1ec').sum()),
        'selected':len(selected),'columns':len(normalized.columns)},'sql':answers,'sql_n':len(sql),'sql_date_changes':date_changes,
     'sql_landing_success_rate':{'query':landing_rate_sql,'rows':landing_rates,'scope':'All SQL records, including no attempt'},
     'dash':dash,'geo':{'pad':list(pad),'proximity':prox},'ml':ml,'prospective':prospective,
     'sources':sources,'local_sha256':hashes,
     'versions':{'Python':platform.python_version(),'pandas':pd.__version__,'scikit-learn':sklearn.__version__,
                 'SQLite':sqlite3.sqlite_version,'Folium':folium.__version__}}
(O/'results.json').write_text(json.dumps(out,ensure_ascii=False,default=json_convert,indent=2),encoding='utf-8')
print(json.dumps({k:out[k] for k in ['api','sql','versions']},ensure_ascii=False,default=json_convert))
for section in (ml,prospective):
    print([(m['model'],m['cv'],m['test'],m['cm']) for m in section['models']], section['baseline']['test'])
