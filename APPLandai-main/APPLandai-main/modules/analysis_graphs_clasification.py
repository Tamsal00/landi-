import plotly.graph_objects as go
import json
from modules.deepseek_client import get_openrouter_analysis  

def generate_test_graphs_json(band_ids, band_lookup=None, samples=None, list_mapid=None):
    results = []

    print("Bandas seleccionadas:", band_ids)
    print("Bandas disponibles (lookup):", band_lookup)
    print("List_mapid:", list_mapid)
    print("Muestras (GeoJSON features):")
    for feature in samples or []:
        print(json.dumps(feature, indent=4, ensure_ascii=False)) 

    for band_id in band_ids:
        band_name = band_lookup.get(str(band_id), f"Banda {band_id}")
        tile_id = list_mapid.get(band_name) if isinstance(list_mapid, dict) else None

        print(f"\nGenerando histograma para banda: {band_name} (tile_id: {tile_id})")

        values = [1, 2, 2, 3, 3, 3, 4, 4, 5]  # Simulado
        fig = go.Figure(data=[go.Histogram(x=values)])
        fig.update_layout(title=f"Distribución para {band_name}")
        plot_json = fig.to_plotly_json()

        # Prompt breve y directo
        prompt = (
            f"Describe brevemente el histograma de la banda '{band_name}' "
            #f"con variable en x {values} y variable en y {values}. "
            f"en una frase concisa con lenguaje técnico si aplica. "
            f"Máximo 3 líneas."
        )

        try:
            analysis_text = get_openrouter_analysis(prompt)
            print(f"Análisis IA para {band_name}:\n{analysis_text}\n")
        except Exception as e:
            analysis_text = f"Error al generar análisis con IA: {str(e)}"
            print(f"[Error IA para banda {band_name}]: {analysis_text}")

        results.append({
            "plot": plot_json,
            "analysis": analysis_text
        })

    return results
