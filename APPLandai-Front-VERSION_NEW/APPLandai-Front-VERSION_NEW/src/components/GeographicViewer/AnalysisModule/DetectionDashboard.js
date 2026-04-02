import React, { useEffect, useState } from "react";
import apiClient from "../../Tokens/apiClient";
import { useParams } from "react-router-dom";
import "./DetectionDashboard.css";
import Plot from 'react-plotly.js';

const DetectionDashboard = () => {
  const { projectId } = useParams();
  const [resultados, setResultados] = useState(null);

  useEffect(() => {
    const fetchDetectionData = async () => {
      try {
        const res = await apiClient.get(`/projects/${projectId}/detection-dashboard/`);
        setResultados(res.data);
      } catch (error) {
        console.error("Error cargando análisis de detección:", error);
      }
    };
    fetchDetectionData();
  }, [projectId]);

  return (
    <div className="analysis-module">
      <div className="container p-4">
        <h2 className="text-center fw-bold mb-4">Dashboard de Detección de Objetos</h2>

        {[
          { title: "Distribución de Clases", key: "class_distribution" },
          { title: "Boxplot de Área por Clase", key: "boxplot_area" },
          { title: "Aspect Ratio vs Área", key: "scatter_ratio_area" },
          { title: "Histograma de Área por Clase", key: "histogram_area" },
          { title: "Histograma de Aspect Ratio por Clase", key: "histogram_ratio" }
        ].map(({ title, key }) => (
          <div className="card mb-5" key={key}>
            <div className="card-header">{title}</div>
            <div className="card-body text-center">
              {resultados?.[key] ? (
                <Plot
                  data={resultados[key].data}
                  layout={{ ...resultados[key].layout, autosize: true, height: 300 }}
                  useResizeHandler={true}
                  style={{ width: '100%', height: '100%' }}
                />
              ) : (
                <div className="placeholder-box">[Gráfica no disponible]</div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default DetectionDashboard;
