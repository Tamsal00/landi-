import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import ClassificationDashboard from "./ClassificationDashboard";
import DetectionDashboard from "./DetectionDashboard";
import apiClient from "../../Tokens/apiClient";

const AnalysisPage = () => {
  const { projectId } = useParams();
  const [processType, setProcessType] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchProcessType = async () => {
      try {
        const res = await apiClient.get(`/projects/${projectId}/`);
        const type = res.data.process_type;
        setProcessType(typeof type === "object" ? type.id : type);
      } catch (err) {
        console.error("Error al obtener el proyecto:", err);
        setError("No se pudo cargar el análisis. Intenta de nuevo.");
      } finally {
        setLoading(false);
      }
    };

    fetchProcessType();
  }, [projectId]);

  if (loading) {
    return (
      <div className="d-flex justify-content-center align-items-center" style={{ height: "100vh" }}>
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Cargando análisis...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return <div className="text-center mt-5 text-danger">{error}</div>;
  }

  return (
    <div className="dashboard-container">
      {processType === 1 ? <ClassificationDashboard /> : <DetectionDashboard />}
    </div>
  );
};

export default AnalysisPage;
