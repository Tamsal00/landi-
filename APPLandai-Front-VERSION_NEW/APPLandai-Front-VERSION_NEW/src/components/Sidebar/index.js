import React, { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  FaSatellite,
  FaMap,
  FaChartBar,
  FaBrain,
  FaCheckSquare,
  FaSave,
  FaChevronLeft,
  FaChevronRight,
  FaArrowLeft
} from "react-icons/fa";
import SatelliteModule from "../GeographicViewer/Satellitemodule/Satellitemodule";
import SamplingModule from "../GeographicViewer/SamplingModule/SamplingModule";
import AnalysisModule from "../GeographicViewer/AnalysisModule/Analysismodule";
import "bootstrap/dist/css/bootstrap.min.css";
import "./Sidebar.css";

const Sidebar = ({ isOpen, onToggle, onDrawingEnabled, onAreaLoaded }) => {
  const { projectId } = useParams();
  const [activeModule, setActiveModule] = useState(null);
  const [expanded, setExpanded] = useState(true);
  const [isSatelliteEnabled, setIsSatelliteEnabled] = useState(false);
  const [isSampling, setIsSampling] = useState(false);
  const [analysisKey, setAnalysisKey] = useState(0);
  const navigate = useNavigate();

  const [moduleProgress, setModuleProgress] = useState({
    1: true,
    2: false,
    3: false,
    4: false,
    5: false,
    6: false,
  });

  const [completedModules, setCompletedModules] = useState([]);

  const modules = [
    { id: 1, title: "Imágenes Satelitales", icon: <FaSatellite />, description: "Consulta y Despliegue de Imágenes Satelitales" },
    { id: 2, title: "Muestreo", icon: <FaMap />, description: "Crear y gestionar puntos de muestreo" },
    { id: 3, title: "Análisis", icon: <FaChartBar />, description: "Análisis espectral y estadístico" },
    { id: 4, title: "Entrenamiento", icon: <FaBrain />, description: "Entrenamiento de Modelos" },
    { id: 5, title: "Predicción y Validación", icon: <FaCheckSquare />, description: "Predicción y Validación" },
    { id: 6, title: "Exportar", icon: <FaSave />, description: "Guardar y/o Exportar" },
  ];

  const handleToggleSidebar = () => {
    setExpanded(!expanded);
  };

  const handleNavigateBack = () => {
    navigate(-1);
  };

  const handleModuleClick = (moduleId) => {
    if (!moduleProgress[moduleId]) return;

    setActiveModule(moduleId);

    if (moduleId === 3) {
      // Reiniciar AnalysisModule para volver a mostrar el modal
      setAnalysisKey((prev) => prev + 1);
    }

    if (moduleId === 1) {
      setIsSatelliteEnabled(true);
      setIsSampling(false);
    } else if (moduleId === 2) {
      setIsSatelliteEnabled(false);
      setIsSampling(true);
    } else {
      setIsSatelliteEnabled(false);
      setIsSampling(false);
    }
  };

  const unlockModule = (moduleId) => {
    setModuleProgress((prev) => ({ ...prev, [moduleId]: true }));
  };

  const handleModuleComplete = (moduleId, unlockExtra = []) => {
    if (!completedModules.includes(moduleId)) {
      setCompletedModules((prev) => [...prev, moduleId]);
      const nextModule = moduleId + 1;

      setModuleProgress((prev) => ({ ...prev, [nextModule]: true }));

      unlockExtra.forEach((mod) => {
        setModuleProgress((prev) => ({ ...prev, [mod]: true }));
      });

      if (nextModule === 2) {
        setActiveModule(2);
        setIsSatelliteEnabled(false);
        setIsSampling(true);
      }
    }
  };

  return (
    <div className={`sidebar ${expanded ? "sidebar-open" : "sidebar-closed"} d-flex flex-column`}>
      <button className="toggle-btn" onClick={handleToggleSidebar}>
        {expanded ? <FaChevronLeft /> : <FaChevronRight />}
      </button>

      {/* Menú de módulos */}
      <div className="sidebar-menu">
        {modules.map((module) => (
          <button
            key={module.id}
            className={`btn btn-block sidebar-btn ${activeModule === module.id ? "active" : ""}`}
            onClick={() => handleModuleClick(module.id)}
            disabled={!moduleProgress[module.id]}
          >
            {module.icon} {expanded && <span className="ms-2">{module.title}</span>}
          </button>
        ))}
      </div>

      {/* Contenido de módulos */}
      <div className={`sidebar-content p-3 ${expanded ? 'sidebar-content-open' : 'sidebar-content-close'} ${activeModule === 1 && isSatelliteEnabled ? 'd-block' : 'd-none'}`}>
        <SatelliteModule
          onGenerateMosaic={() => {}}
          onDrawingEnabled={onDrawingEnabled}
          onAreaLoaded={onAreaLoaded}
          onModuleComplete={() => handleModuleComplete(1)}
        />
      </div>

      <div className={`sidebar-content p-3 ${expanded ? 'sidebar-content-open' : 'sidebar-content-close'} ${activeModule === 2 && isSampling ? 'd-block' : 'd-none'}`}>
        <SamplingModule
          onModuleComplete={() => handleModuleComplete(2, [3, 4])}
        />
      </div>

      <div
        className={`sidebar-content p-3 ${
          expanded ? "sidebar-content-open" : "sidebar-content-close"
        } ${activeModule === 3 ? "analysis-wrapper" : ""} ${
          activeModule === 3 ? "d-block" : "d-none"
        }`}
      >
        <AnalysisModule
          key={analysisKey}
          projectId={projectId}
          onClose={() => setActiveModule(null)}
        />
      </div>

      {/* Botón de volver */}
      <div className="sidebar-footer mx-2">
        <button className="btn btn-outline-secondary w-100" onClick={handleNavigateBack}>
          <FaArrowLeft color="#fff" /> <span>{expanded && "Volver"}</span>
        </button>
      </div>
    </div>
  );
};

export default Sidebar;
