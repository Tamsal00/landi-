import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import apiClient from "../../Tokens/apiClient";
import IntroModal from "./IntroModal";

const AnalysisModule = ({ projectId, onClose }) => {
  const [processType, setProcessType] = useState(null);
  const [showIntro, setShowIntro] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchProject = async () => {
      try {
        const res = await apiClient.get(`/projects/${projectId}/`);
        const type = res.data.process_type;
        setProcessType(typeof type === "object" ? type.id : type);
      } catch (error) {
        console.error("Error obteniendo el proyecto:", error);
      }
    };
    fetchProject();
  }, [projectId]);

  const handleGenerateAnalysis = () => {
    setShowIntro(false); // Oculta el modal al hacer clic
    window.open(`/project/${projectId}/analysis`, "_blank");
  };

  const handleSkip = () => {
    setShowIntro(false);
    onClose?.(); // Ejecuta onClose si existe
  };

  if (processType === null) return <p>Cargando información del proyecto...</p>;

  return (
    <div className="analysis-module">
      {showIntro && (
        <IntroModal
          processType={processType}
          onGenerate={handleGenerateAnalysis}
          onSkip={handleSkip}
          projectId={projectId} 
        />
      )}
    </div>
  );
};

export default AnalysisModule;
