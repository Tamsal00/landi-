import React, { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import apiClient from "../Tokens/apiClient";
import "./Editproject.css";
import { confirmAlert } from "react-confirm-alert";
import "react-confirm-alert/src/react-confirm-alert.css";

const EditProject = () => {
  const { id } = useParams(); // Se obtiene el ID del proyecto desde la URL
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    name: "",
    description: "",
    tags: "",
    process_type: "", // Se usará para mostrar el nombre del tipo de proceso
  });
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchProject = async () => {
      try {
        const response = await apiClient.get(`/projects/${id}/`);
        setFormData({
          name: response.data.name,
          description: response.data.description || "",
          tags: response.data.tags || "",
          // Se asume que el serializer devuelve un objeto 'process_type' con la propiedad 'name'
          process_type: response.data.process_type ? response.data.process_type.name : "",
        });
      } catch (err) {
        console.error("Error al obtener el proyecto:", err);
        setError("Error al cargar el proyecto.");
      }
    };
    fetchProject();
  }, [id]);

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);

    try {
      // Construimos el payload sin enviar el tipo de proceso, ya que no es editable
      const payload = {
        name: formData.name,
        description: formData.description,
        tags: formData.tags,
      };
      await apiClient.patch(`/projects/${id}/`, payload);
      confirmAlert({
        message: "Proyecto actualizado con éxito!",
        buttons: [
          {
            label: "Ok",
          },
        ],
      });
      navigate("/homepage"); // Redirigir al homepage después de actualizar
    } catch (err) {
      console.error("Error al actualizar el proyecto:", err);
      setError("Error al actualizar el proyecto.");
    }
  };

  return (
    <div className="edit-project-page">
      <div className="edit-project-box">
        <h2 className="edit-project-title">Editar proyecto</h2>
        {error && <p className="edit-project-error">{error}</p>}
        <form onSubmit={handleSubmit} className="edit-project-form">
          <div>
            <label htmlFor="name">Nombre</label>
            <input
              type="text"
              id="name"
              name="name"
              value={formData.name}
              onChange={handleChange}
              required
            />
          </div>
          <div>
            <label htmlFor="description">Descripción</label>
            <textarea
              id="description"
              name="description"
              value={formData.description}
              onChange={handleChange}
              rows="3"
            />
          </div>
          <div>
            <label htmlFor="tags">Etiquetas (Opcional)</label>
            <input
              type="text"
              id="tags"
              name="tags"
              value={formData.tags}
              onChange={handleChange}
              placeholder="ej: Mineria, Clasificación"
            />
          </div>
          <div>
            <label htmlFor="process_type">Tipo de Proceso</label>
            <input
              type="text"
              id="process_type"
              name="process_type"
              value={formData.process_type}
              disabled
            />
          </div>
          <div className="d-flex justify-content-between">
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => navigate("/homepage")}
            >
              CANCELAR
            </button>
            <button type="submit" className="btn btn-primary">
              GUARDAR
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default EditProject;
