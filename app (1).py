import pandas as pd
import geopandas as gpd
import json

# Carica dati Excel dal file "Dati.xlsx", foglio "Foglio1"
df = pd.read_excel("/Users/Valeriodellasala/Dati.xlsx", sheet_name="Foglio1")
df.fillna("", inplace=True)

# Colonne numeriche di interesse - converti a float
numerical_cols = ['Impatto totale', 'Impatto economico', 'Impatto ambientale', 'Impatto sociale']
for col in numerical_cols:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')

# Riduci dati alle colonne di interesse per visualizzazione
df_simple = df[['ISO','Year','Event','Impatto totale','Impatto economico','Impatto ambientale','Impatto sociale']]
data_json = df_simple.to_dict(orient='records')

# ----- CONVERTI SHAPEFILE IN GEOJSON -----
# Assumi che il file shapefile sia "countries.shp" nella cartella di lavoro
gdf = gpd.read_file("/Users/Valeriodellasala/Downloads/110m_cultural/ne_110m_admin_0_countries.shp")

# Assicura CRS WGS84 EPSG:4326 per compatibilità web
gdf = gdf.to_crs(epsg=4326)

# Rinomina la colonna codici ISO2 in "ISO_A2" se non presente
if "ISO_A2" not in gdf.columns:
    possible_iso_cols = [c for c in gdf.columns if "ISO" in c.upper()]
    if possible_iso_cols:
        gdf = gdf.rename(columns={possible_iso_cols[0]: "ISO_A2"})
    else:
        raise ValueError("Colonna ISO2 non trovata in shapefile; rinomina la colonna corretta in 'ISO_A2'.")

geojson_str = gdf.to_json()

# Colori per scala del choropleth
color_scale = [
    [0, '#d7191c'],  # rosso -2 
    [0.25, '#fdae61'], 
    [0.5, '#ffffbf'],  # giallo zero
    [0.75, '#a6d96a'],
    [1, '#1a9641']   # verde 2
]

color_scale_js = json.dumps(color_scale)

# ---- CREA FILE HTML INTERATTIVO ----
html_template = f"""
<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="UTF-8"/>
<title>Dati Eventi Sportivi</title>
<script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
<script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
<link rel="stylesheet" href="https://cdn.datatables.net/1.13.4/css/jquery.dataTables.min.css"/>
<script src="https://cdn.datatables.net/1.13.4/js/jquery.dataTables.min.js"></script>
<style>
  body {{
    font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif;
    background-color: #f7f7f7;
    color: #222;
    margin: 30px;
  }}
  h1 {{
    font-weight: 700;
    font-size: 2.3rem;
    margin-bottom: 30px;
  }}
  #controls {{
    display: flex;
    gap: 35px;
    align-items: center;
    margin-bottom: 30px;
    background: #fff;
    padding: 20px 30px;
    border-radius: 12px;
    box-shadow: 0 6px 18px rgba(0,0,0,0.08);
    max-width: 850px;
    flex-wrap: wrap;
  }}
  label {{
    font-weight: 600;
    font-size: 1rem;
    white-space: nowrap;
  }}
  select {{
    padding: 9px 18px;
    font-size: 1rem;
    border: 2px solid #bbb;
    border-radius: 8px;
    background-color: #fff;
    color: #333;
    transition: border-color 0.25s ease;
    cursor: pointer;
  }}
  select:hover, select:focus {{
    border-color: #009a49;
    box-shadow: 0 0 8px #009a4980;
    outline: none;
  }}
  #map, #bar-chart, #chart2, #chart3, #chart4, #chart5, #chart6 {{
    background: white;
    border-radius: 14px;
    box-shadow: 0 6px 20px rgba(0,0,0,0.12);
    margin-bottom: 30px;
  }}
  #map {{
    height: 600px;
  }}
  #bar-chart, #chart2, #chart3, #chart4, #chart5, #chart6 {{
    height: 400px;
  }}
  table.dataTable {{
    background: white !important;
    border-radius: 12px !important;
    box-shadow: 0 6px 18px rgba(0,0,0,0.1);
  }}
  table.dataTable thead {{
    background-color: #009a49 !important;
    color: #fff !important;
  }}
</style>
</head>
<body>

<h1>Dati Eventi Sportivi</h1>

<div id="controls">
  <label for="event-select">Seleziona Evento:</label>
  <select id="event-select"></select>

  <label for="year-select">Seleziona Anno:</label>
  <select id="year-select" disabled></select>
</div>

<div id="map"></div>
<div id="bar-chart"></div>
<div id="chart2"></div>
<div id="chart3"></div>
<div id="chart4"></div>
<div id="chart5"></div>
<div id="chart6"></div>

<table id="data-table" class="display" style="width:100%;">
  <thead>
    <tr>
      <th>ISO</th><th>Anno</th><th>Evento</th><th>Impatto totale</th><th>Impatto economico</th><th>Impatto ambientale</th><th>Impatto sociale</th>
    </tr>
  </thead>
  <tbody></tbody>
</table>

<script>
const data = {json.dumps(data_json, ensure_ascii=False)};
const geojson = {geojson_str};
const color_scale = {color_scale_js};

const events = [...new Set(data.map(d => d.Event).filter(e => e !== ""))].sort();
const eventToYears = events.reduce((acc, ev) => {{
  acc[ev] = [...new Set(data.filter(d => d.Event === ev).map(d => d.Year).filter(y => y !== ""))].sort((a,b)=>a-b);
  return acc;
}}, {{}});

const eventSelect = document.getElementById('event-select');
const yearSelect = document.getElementById('year-select');

function populateEventSelect() {{
  eventSelect.innerHTML = '<option value="">Tutti</option>';
  events.forEach(ev => {{
    eventSelect.innerHTML += `<option value="${{ev}}">${{ev}}</option>`;
  }});
}}

function populateYearSelect(event) {{
  yearSelect.innerHTML = '';
  if (!event || event === "") {{
    yearSelect.innerHTML = '<option value="">Tutti</option>';
    yearSelect.disabled = true;
    return;
  }}
  const years = eventToYears[event] || [];
  if (years.length === 0) {{
    yearSelect.disabled = true;
    yearSelect.innerHTML = '<option value="">Nessun anno disponibile</option>';
    return;
  }}
  yearSelect.disabled = false;
  yearSelect.innerHTML = '<option value="">Tutti</option>';
  years.forEach(y => {{
    yearSelect.innerHTML += `<option value="${{y}}">${{y}}</option>`;
  }});
}}

function filterData() {{
  const ev = eventSelect.value;
  const yr = yearSelect.value;
  return data.filter(d => 
    (ev === "" || d.Event === ev) &&
    (yr === "" || d.Year.toString() === yr)
  );
}}

function updateAll() {{
  const filtered = filterData();

  // Mappa Impatto Totale
  const mapData = [{{
    type: 'choropleth',
    geojson: geojson,
    locations: filtered.map(d => d.ISO),
    z: filtered.map(d => {{
      let val = d['Impatto totale'] || 0;
      if(val < -2) return -2;
      if(val > 2) return 2;
      return val;
    }}),
    text: filtered.map(d => d.Event + ', ' + d.Year),
    colorscale: color_scale,
    cmin: -2,
    cmax: 2,
    marker: {{line: {{width: 0.5, color: '#555'}}}},
    colorbar: {{title: 'Impatto totale', ticks:'outside', tickvals: [-2,-1,0,1,2]}},
    featureidkey: 'properties.ISO_A2'
  }}];

  const mapLayout = {{
    geo: {{
      scope: 'world',
      projection: {{type: 'equirectangular'}},
      showland: true,
      landcolor: '#eee',
      showcountries: true,
      countrycolor: '#bbb'
    }},
    margin: {{ t:0, b:0, l:0, r:0 }},
    title: 'Mappa Impatto Totale',
  }};

  Plotly.react('map', mapData, mapLayout, {{responsive:true}});

  // Grafico 1: Impatto Economico medio per evento
const groupEconomico = {};
filtered.forEach(d => {
  if(d.Event) {
    if(!groupEconomico[d.Event]) groupEconomico[d.Event] = [];
    let v = parseFloat(d['Impatto economico']);
    if(!isNaN(v)) groupEconomico[d.Event].push(v);
  }
});
const x1 = Object.keys(groupEconomico);
const y1 = x1.map(ev => {
  const vals = groupEconomico[ev];
  return vals.length ? vals.reduce((a,b) => a+b) / vals.length : 0;
});

Plotly.react('bar-chart', [{x: x1, y: y1, type:'bar', marker:{color:'#009a49'}}], {
  title:'Impatto Economico medio per evento', margin:{t:40,b:60}, xaxis:{tickangle:-40}
}, {responsive:true});


  Plotly.react('bar-chart', [{x:x1, y:y1, type:'bar', marker:{color:'#009a49'}}], {{
    title:'Impatto Economico medio per evento', margin:{{t:40,b:60}}, xaxis:{{tickangle:-40}}
  }}, {{responsive:true}});

  // Grafico 2: Impatto Ambientale medio per evento (barre)
  const groupAmbientale = {{}};
  filtered.forEach(d => {{
    if(d.Event) {{
      if(!groupAmbientale[d.Event]) groupAmbientale[d.Event] = [];
      let v = parseFloat(d['Impatto ambientale']);
      if(!isNaN(v)) groupAmbientale[d.Event].push(v);
    }}
  }});
  const x2 = Object.keys(groupAmbientale);
  const y2 = x2.map(e => {{
    const vals = groupAmbientale[e];
    return vals.length ? vals.reduce((a,b) => a+b)/vals.length : 0;
  }});
  Plotly.react('chart2', [{x:x2, y:y2, type:'bar', marker:{color:'#fdae61'}}], {{
    title:'Impatto Ambientale medio per evento', margin:{{t:40,b:60}}, xaxis:{{tickangle:-40}}
  }}, {{responsive:true}});

  // Grafico 3: Impatto Sociale medio per evento (line)
  const groupSociale = {{}};
  filtered.forEach(d => {{
    if(d.Event) {{
      if(!groupSociale[d.Event]) groupSociale[d.Event] = [];
      let v = parseFloat(d['Impatto sociale']);
      if(!isNaN(v)) groupSociale[d.Event].push(v);
    }}
  }});
  const x3 = Object.keys(groupSociale);
  const y3 = x3.map(e => {{
    const vals = groupSociale[e];
    return vals.length ? vals.reduce((a,b) => a+b)/vals.length : 0;
  }});
  Plotly.react('chart3', [{x:x3, y:y3, type:'scatter', mode:'lines+markers', line:{color:'#d73027'}}], {{
    title:'Impatto Sociale medio per evento', margin:{{t:40,b:60}}, xaxis:{{tickangle:-40}}
  }}, {{responsive:true}});

  // Grafico 4: Distribuzione Impatto Totale (istogramma)
  const zVals = filtered.map(d => d['Impatto totale']).filter(v => v !== undefined && v !== null);
  Plotly.react('chart4', [{x:zVals, type:'histogram', marker: {color:'#66bd63'}}], {{
    title:'Distribuzione Impatto Totale', bargap:0.2
  }}, {{responsive:true}});

  // Grafico 5: Boxplot Impatto Economico per Evento
  const boxData = [];
  Object.entries(groupEconomico).forEach(([event, vals]) => {{
    if(vals.length > 0) {{
      boxData.push({{y: vals, type:'box', name: event}});
    }}
  }});
  const boxLayout = {{
    title: 'Boxplot Impatto Economico per Evento',
    margin: {{ t: 40, b: 120 }},
    yaxis: {{title: 'Valori Impatto Economico'}},
    boxmode: 'group',
  }};
  Plotly.react('chart5', boxData, boxLayout, {{responsive:true}});

  // Grafico 6: Scatter Impatto Economico vs Impatto Sociale
  const scatterX = filtered.map(d => d['Impatto economico']);
  const scatterY = filtered.map(d => d['Impatto sociale']);
  const scatterText = filtered.map(d => `${{d.Event}} - ${{d.Year}}`);
  Plotly.react('chart6', [{{
    x: scatterX,
    y: scatterY,
    mode: 'markers',
    type: 'scatter',
    text: scatterText,
    marker: {{
      color: '#1a9850',
      size: 9,
      line: {{width: 1, color: '#333'}}
    }}
  }}], {{
    title: 'Impatto Economico vs Sociale',
    xaxis: {{ title: 'Impatto Economico' }},
    yaxis: {{ title: 'Impatto Sociale' }},
    margin: {{t:40,b:60}},
  }}, {{responsive:true}});

  // Aggiorna tabella con dati filtrati
  if($.fn.dataTable.isDataTable('#data-table')) {{
    $('#data-table').DataTable().clear().destroy();
  }}
  const tbody = $('#data-table tbody');
  tbody.empty();
  filtered.forEach(d => {{
    tbody.append(`<tr>
      <td>${{d.ISO}}</td><td>${{d.Year}}</td><td>${{d.Event}}</td><td>${{d['Impatto totale'] || ''}}</td>
      <td>${{d['Impatto economico'] || ''}}</td><td>${{d['Impatto ambientale'] || ''}}</td><td>${{d['Impatto sociale'] || ''}}</td>
    </tr>`);
  }});
  $('#data-table').DataTable({{paging:true, searching:true, order:[[1,'asc']]}})
}}

populateEventSelect();
populateYearSelect(null);

eventSelect.addEventListener('change', e => {{
  populateYearSelect(e.target.value);
  updateAll();
}});
yearSelect.addEventListener('change', updateAll);

updateAll();

</script>

</body>
</html>
"""

# Scrivi il file html su disco
with open("output.html", "w", encoding="utf-8") as file:
    file.write(html_template)
