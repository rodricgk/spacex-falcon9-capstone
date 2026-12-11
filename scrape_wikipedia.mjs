// Run as a read-only evaluation in the browser console on the article below.
const source = 'https://en.wikipedia.org/wiki/List_of_Falcon_9_and_Falcon_Heavy_launches_(2010%E2%80%932019)';
const rows = [...document.querySelectorAll('tr[id^="F9-"]')].filter(row => row.cells.length >= 10);
const clean = value => value.replace(/\[\w+\]/g, '').replace(/\s+/g, ' ').trim();
const fields = [1, 2, 3, 4, 8, 9];
const data = rows.map(row => [row.id, ...fields.map(i => clean(row.cells[i].innerText))]);
console.log({source, count: data.length, first: data.slice(0, 5), last: data.at(-1)?.[0]});
// Observed on 2026-12-11: 77 main rows across seven tables, F9-001 through F9-077.
