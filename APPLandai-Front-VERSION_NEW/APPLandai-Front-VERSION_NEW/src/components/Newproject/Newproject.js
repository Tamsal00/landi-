import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import apiClient from "../Tokens/apiClient";
import "./Newproject.css";

const NewProject = () => {
  const navigate = useNavigate();
  const [processTypes, setProcessTypes] = useState([]);
  const [newProject, setNewProject] = useState({
    name: "",
    description: "",
    process_type_id: "",
    tags: "",
  });
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchProcessTypes = async () => {
      try {
        const response = await apiClient.get("/process-types/");
        setProcessTypes(response.data);
      } catch (err) {
        console.error("Error al cargar tipos de proceso:", err);
        setError("Error al cargar tipos de proceso. Por favor, inténtelo nuevamente.");
      }
    };
    fetchProcessTypes();
  }, []);

  /**
   * Método para creación de proyecto
   * @param {*} e 
   */
  const handleCreateProject = async (e) => {
    e.preventDefault();
    try {
      await apiClient.post("/projects/", newProject);
      navigate("/"); // Redirigir al homepage después de crear el proyecto
    } catch (err) {
      console.error("Error al crear proyecto:", err.response?.data || err.message);
      setError("Error al crear proyecto. Verifique los datos e inténtelo nuevamente.");
    }
  };

  return (
    <div className="new-project">
      <div className="new-project-box">
        <h2>Nuevo proyecto</h2>
        <form onSubmit={handleCreateProject}>
          <label>
            Nombre
            <input
              type="text"
              value={newProject.name}
              onChange={(e) => setNewProject({ ...newProject, name: e.target.value })}
              required
            />
          </label>
          <label>
            Descripción
            <textarea
              value={newProject.description}
              onChange={(e) => setNewProject({ ...newProject, description: e.target.value })}
            />
          </label>
          <label>
            Tipo de Proceso
            <select
              value={newProject.process_type_id}
              onChange={(e) => setNewProject({ ...newProject, process_type_id: e.target.value })}
              required
            >
              <option value="">Selecciona el tipo de proceso</option>
              {processTypes.map((type) => (
                <option key={type.id} value={type.id}>
                  {type.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Etiquetas (Opcional)
            <input
              type="text"
              value={newProject.tags}
              onChange={(e) => setNewProject({ ...newProject, tags: e.target.value })}
              placeholder="ej: Mineria, Clasificación"
            />
          </label>
          {error && <p className="error-message">{error}</p>}
          <div className="d-flex justify-content-between">
            <button type="button" className="btn btn-primary"  onClick={() => navigate("/")}>
              CANCELAR
            </button>
            <button type="submit" className="btn btn-primary">CREAR</button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default NewProject;
