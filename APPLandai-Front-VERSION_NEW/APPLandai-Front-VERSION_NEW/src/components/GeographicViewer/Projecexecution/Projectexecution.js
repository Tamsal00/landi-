import { useState, useCallback } from "react";
import { useParams } from "react-router-dom";
import { Sidebar } from "@/components/ProjectSidebar";
import MapComponent from "@/components/MapComponent";
import { UserHeader } from "@/components/UserHeader";
import "./Projectexecution.css";

const ProjectExecution = () => {
  const { id } = useParams();
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [drawingEnabled, setDrawingEnabled] = useState(false);
  const [areaGeojson, setAreaGeojson] = useState(null);

  const handleAreaDrawn = useCallback((geojson) => {
    setAreaGeojson(geojson);
    console.log("Área dibujada:", geojson);
  }, []);

  const handleDrawingEnabled = useCallback((enabled) => {
    setDrawingEnabled(enabled);
  }, []);

  const handleAreaLoaded = useCallback((geojson) => {
    setAreaGeojson(geojson);
  }, []);

  return (
    <div className="project-execution-container">
      <UserHeader projectId={id} />
      <div className="project-content">
        <Sidebar 
          isOpen={isSidebarOpen} 
          onToggle={() => setIsSidebarOpen(!isSidebarOpen)}
          onDrawingEnabled={handleDrawingEnabled}
          onAreaLoaded={handleAreaLoaded}
        />
        <main className="map-container">
          <MapComponent 
            onAreaDrawn={handleAreaDrawn}
            drawingEnabled={drawingEnabled}
          />
        </main>
      </div>
    </div>
  );
};

export default ProjectExecution;