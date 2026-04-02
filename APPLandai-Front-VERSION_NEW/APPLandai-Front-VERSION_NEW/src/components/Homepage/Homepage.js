import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { FaSignOutAlt, FaFolder, FaEdit, FaTrashAlt, FaPlus } from "react-icons/fa"; // Importar íconos necesarios
import { confirmAlert } from "react-confirm-alert";
import "react-confirm-alert/src/react-confirm-alert.css";
import "./Homepage.css";
import apiClient from "../Tokens/apiClient"; // Cliente con manejo de tokens

const Homepage = () => {
  const navigate = useNavigate();
  const [projects, setProjects] = useState([]);
  const [error, setError] = useState("");
  const [user, setUser] = useState(null);

  // Obtener información del usuario autenticado al cargar la página
  useEffect(() => {
    try {
      const raw = localStorage.getItem("user");
      if (!raw) return;                    // nada guardado
      const t = raw.trim();
      if (t[0] !== '{' && t[0] !== '[') {  // no parece JSON
        localStorage.removeItem("user");
        return;
      }
      const parsed = JSON.parse(raw);      // puede lanzar
      if (parsed && typeof parsed === "object") setUser(parsed);
    } catch {
      localStorage.removeItem("user");     // limpia valor inválido
      setUser(null);
    }
  }, []);
  
  // Obtener proyectos al cargar la página
  useEffect(() => {
    const fetchProjects = async () => {
      try {
        const response = await apiClient.get("/projects/");
        setProjects(response.data);
      } catch (err) {
        console.error("Error al cargar proyectos:", err);
        setError("Error al cargar proyectos. Por favor, inténtelo nuevamente.");
      }
    };

    fetchProjects();
  }, []);

  // Cerrar sesión
  const handleLogout = () => {
    try { localStorage.clear(); } catch {}
    navigate("/", { replace: true });
  };

  // Confirmar eliminación
  const confirmDeleteProject = (projectId) => {
    confirmAlert({
      title: "Eliminar Proyecto",
      message: "Esta acción no se podrá deshacer. ¿Estás seguro de que quieres eliminar este proyecto?",
      buttons: [
        {
          label: "Sí, eliminar",
          onClick: () => handleDeleteProject(projectId),
        },
        {
          label: "Cancelar",
        },
      ],
    });
  };

  // Manejar eliminación de proyectos
  const handleDeleteProject = async (projectId) => {
    try {
      await apiClient.delete(`/projects/${projectId}/`);
      setProjects((prevProjects) => prevProjects.filter((project) => project.id !== projectId));
      setError(""); // Limpiar errores anteriores
    } catch (err) {
      console.error("Error al eliminar proyecto:", err);
      setError("No se pudo eliminar el proyecto. Intente nuevamente.");
    }
  };

  return (
    <div className="homepage">
      <header>
        <h1>
          Bienvenid@ a LandAI, {(user?.first_name) || "Usuario"}
        </h1>
      </header>
      <div className="homepage-box row ">
        <div className="col-12">
          <button
            type="button"
            className="create-project-button"
            onClick={() => navigate("/new-project")}
          >
            <FaPlus className="create-project-icon" />
            Crear proyecto
          </button>
        </div>
        <div className="col-12">
          <div className="projects-list row justify-content-space-between align-items-start
          ">
            {projects.map((project) => (
              <>
              <div className="p-1 col-5 col-md-4 col-lg-3">
                <div key={project.id} className="project-card my-1 mx-1">
                    <div className="project-card-header"
                        onClick={() => navigate(`/projects/map/${project.id}`)}
                      >
                      {/* Al hacer click en el ícono, se redirige a la ruta con el id del proyecto */}
                      <FaFolder className="folder-icon"/>
                      <h3>{project.name}</h3>
                    </div>
                    <div className="d-flex justify-content-between project-actions">
                      <FaEdit
                        className="edit-icon"
                        title="Editar"
                        onClick={() => navigate(`/projects/edit/${project.id}`)}
                      />
                      <p>Creación: {new Date(project.created_at).toLocaleDateString()}</p>
                      <FaTrashAlt
                        className="delete-icon"
                        title="Eliminar"
                        onClick={() => confirmDeleteProject(project.id)}
                      />
                    </div>
                  </div>
              </div>
              </>
            ))}
          </div>
          {error && <p className="error-message">{error}</p>}
        </div>
      </div>
    </div>
  );
};

export default Homepage;
