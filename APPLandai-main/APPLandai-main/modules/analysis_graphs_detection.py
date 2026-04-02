import plotly.graph_objects as go
import json
from collections import defaultdict
from modules.deepseek_client import get_openrouter_analysis  

def generate_detection_graphs_json(samples):
    """
    Recibe samples en formato GeoJSON y genera:
    - Distribución de clases
    - Boxplot de área por clase
    - Histograma de área
    - Histograma de aspect ratio
    - Dispersograma (aspect_ratio vs área)
    """

    results = {
        "class_distribution": None,
        "boxplot_area": None,
        "histogram_area": None,
        "histogram_aspect_ratio": None,
        "scatter_area_aspect": None,
    }

    areas_by_class = defaultdict(list)
    aspect_by_class = defaultdict(list)
    all_areas = []
    all_aspects = []
    all_classes = []

    for feature in samples:
        props = feature.get("properties", {})
        geom = feature.get("geometry", {})

        class_name = props.get("clase") or props.get("class_name") or "Sin clase"

        area = props.get("area", 1) 
        aspect_ratio = props.get("aspect_ratio", 1)

        areas_by_class[class_name].append(area)
        aspect_by_class[class_name].append(aspect_ratio)
        all_areas.append(area)
        all_aspects.append(aspect_ratio)
        all_classes.append(class_name)

    # Distribución de clases
    class_counts = {k: len(v) for k, v in areas_by_class.items()}
    fig1 = go.Figure(data=[go.Bar(x=list(class_counts.keys()), y=list(class_counts.values()))])
    fig1.update_layout(title="Distribución de clases")
    results["class_distribution"] = fig1.to_plotly_json()

    # Boxplot de área por clase
    fig2 = go.Figure()
    for clase, values in areas_by_class.items():
        fig2.add_trace(go.Box(y=values, name=clase))
    fig2.update_layout(title="Boxplot de área (px²)")
    results["boxplot_area"] = fig2.to_plotly_json()

    # Histograma de área
    fig3 = go.Figure(data=[go.Histogram(x=all_areas)])
    fig3.update_layout(title="Histograma de área")
    results["histogram_area"] = fig3.to_plotly_json()

    # Histograma de aspect ratio
    fig4 = go.Figure(data=[go.Histogram(x=all_aspects)])
    fig4.update_layout(title="Histograma de Aspect Ratio")
    results["histogram_aspect_ratio"] = fig4.to_plotly_json()

    # Dispersión aspect ratio vs área
    fig5 = go.Figure(data=[go.Scatter(x=all_areas, y=all_aspects, mode='markers')])
    fig5.update_layout(title="Aspect Ratio vs Área", xaxis_title="Área", yaxis_title="Aspect Ratio")
    results["scatter_area_aspect"] = fig5.to_plotly_json()

    return results
