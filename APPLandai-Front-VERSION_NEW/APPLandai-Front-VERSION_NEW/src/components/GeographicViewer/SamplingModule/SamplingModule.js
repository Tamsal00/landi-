import React, { useEffect, useState } from "react";
import "./Sampling.css";
import {
  FaChevronLeft,
  FaFileUpload,
  FaLocationArrow,
  FaTrashAlt,
  FaPencilAlt,
  FaSave, 
  FaCog,
  FaArrowLeft
} from "react-icons/fa";
import apiClient from "../../Tokens/apiClient";
import shp from "shpjs";
import { drawGeojson, setActiveOptionsMaps, setGeojson, setIsLoading } from "../../../actions";
import { useDispatch, useSelector } from "react-redux";
import { useParams } from "react-router-dom";
import { confirmAlert } from "react-confirm-alert";

const showAlert = (title, message, onClose) => {
  confirmAlert({
    title: title,
    message: message,
    buttons: [
      {
        label: "OK",
        onClick: onClose
      }
    ]
  });
};

const SamplingModule = ({ onModuleComplete }) => {
  const { projectId } = useParams();
  /** Carga de Muestras */
  const [option, setOption] = useState("");
  const [file, setFile] = useState(null);
  const [showPopup, setShowPopup] = useState(false);
  /** Crear Muestra */
  const [samples, setSamples] = useState([]);
  const [showSampleForm, setShowSampleForm] = useState(false);
  const [sampleName, setSampleName] = useState("");
  const [sampleColor, setSampleColor] = useState(null);
  const [sampleData, setSampleData] = useState(null);
  const [editingIndex, setEditingIndex] = useState(null);
  const [sampleIndex, setSampleIndex] = useState(null);
  const [error, setError] = useState("");
  // Atributo seleccionado por el usuario
  const [attributeType, setAttributeType] = useState("clases");
  // Lista de atributos extraídas del archivo
  const [attributesList, setAttributes] = useState([]);
  // Lista de variables de colores
  const [groupedData, setGroupedData] = useState(null);
  // Información del archivo
  const [dataFile, setDataFile] = useState(null);
  const formData = new FormData();

  const mapGeojson = useSelector((state) => state.maps);
  const [showSampleTypeDialog, setShowSampleTypeDialog] = useState(false);
  // Guarda el tipo de muestra seleccionado ("polygon" o "points")
  const [sampleType, setSampleType] = useState(null);
  // Estado para evitar múltiples activaciones de dibujo para la misma muestra
  const [activeDrawingSample, setActiveDrawingSample] = useState(null);
  const dispatch = useDispatch();

  // Estado para saber el tipo de muestra
  const [lockedSampleType, setLockedSampleType] = useState(null);
  const [samplingOptionsId, setSamplingOptionsId] = useState(null);

  const fetchExistingSamples = async () => {
    try {
      const response = await apiClient.get(`/projects/${projectId}/sampling/`);
      const existingSamples = response.data;
  
      const firstWithGeometry = existingSamples.find(
        (s) => s.sampling_geojson && s.sampling_geojson.type
      );
  
      if (firstWithGeometry) {
        if (firstWithGeometry.sampling_geojson.type.includes("Polygon")) {
          setLockedSampleType("polygon");
        } else if (firstWithGeometry.sampling_geojson.type.includes("Point")) {
          setLockedSampleType("points");
        }
  
        // 👇 Detectar el tipo de opción de muestreo
        if (firstWithGeometry.sampling_options === 1 || firstWithGeometry.sampling_options === 2) {
          setSamplingOptionsId(firstWithGeometry.sampling_options);
        }
      }
  
      setSamples(
        existingSamples.map(sample => ({
          ...sample,
          status: true,
          points: sample.sampling_geojson?.coordinates?.length || 0,
        }))
      );
      if (typeof onModuleComplete === "function") {
        onModuleComplete();
      }
  
      dispatch(setGeojson({ project_id: projectId, data: existingSamples, add_layers: true }));
    } catch (error) {
      console.error("Error cargando muestras existentes:", error);
    }
  };
  

  // Genera la lista de muestras a partir de groupedData
  useEffect(() => {
    if (groupedData && groupedData.length > 0) {
      let sampleItem = groupedData.map((el) => ({
        class_name: el.class_name,
        color: el.color,
        status: false,
        sampling_geojson: el.sampling_geojson,
        points: Array.isArray(el.sampling_geojson?.coordinates)
          ? el.sampling_geojson.coordinates.length
          : 0,
      }));
      setSamples((prevSamples) => [...prevSamples, ...sampleItem]);
    }
  }, [groupedData]);

  // Maneja la adición de geometrías
  useEffect(() => {
    const handleSampleGeometry = (e) => {
      // Verificamos que haya una muestra activa para dibujo
      if (!window.currentSampleInfo) {
        showAlert("Error", "Por favor, activa el modo dibujo para una muestra.", () => {});
        return;
      }
      const { sampleIndex } = window.currentSampleInfo;
      const geometry = e.detail.geometry;
      const updatedSamples = [...samples];
  
      if (updatedSamples[sampleIndex].sampling_geojson) {
        const existing = updatedSamples[sampleIndex].sampling_geojson;
      
        // POLÍGONOS
        if (existing.type === "Polygon" && geometry.type === "Polygon") {
          updatedSamples[sampleIndex].sampling_geojson = {
            type: "MultiPolygon",
            coordinates: [existing.coordinates, geometry.coordinates],
          };
        } else if (existing.type === "MultiPolygon" && geometry.type === "Polygon") {
          if (!Array.isArray(existing.coordinates)) {
            existing.coordinates = [];
          }
          existing.coordinates.push(geometry.coordinates);
          updatedSamples[sampleIndex].sampling_geojson = { ...existing };
        }
      
        // PUNTOS
        else if (existing.type === "Point" && geometry.type === "Point") {
          updatedSamples[sampleIndex].sampling_geojson = {
            type: "MultiPoint",
            coordinates: [existing.coordinates, geometry.coordinates],
          };
        } else if (existing.type === "MultiPoint" && geometry.type === "Point") {
          if (!Array.isArray(existing.coordinates)) {
            existing.coordinates = [];
          }
          existing.coordinates.push(geometry.coordinates);
          updatedSamples[sampleIndex].sampling_geojson = { ...existing };
        }
      
        // CUALQUIER OTRO CASO
        else {
          updatedSamples[sampleIndex].sampling_geojson = geometry;
        }
      
      } else {
        // Primera geometría de la muestra
        updatedSamples[sampleIndex].sampling_geojson = geometry;
      }
      
      // Actualizamos, por ejemplo, el conteo de puntos
      const geo = updatedSamples[sampleIndex].sampling_geojson;
      if (
        geo &&
        (geo.type === "MultiPolygon" || geo.type === "MultiPoint") &&
        Array.isArray(geo.coordinates)
      ) {
        updatedSamples[sampleIndex].points = geo.coordinates.length;
      } else {
        updatedSamples[sampleIndex].points = 1;
      }
  
      setSamples(updatedSamples);
      // NOTA: No se limpia window.currentSampleInfo acá para permitir seguir acumulando
    };
  
    window.addEventListener("sample-geometry-added", handleSampleGeometry);
    return () => {
      window.removeEventListener("sample-geometry-added", handleSampleGeometry);
    };
  }, [samples]);
  
  const drawMap = useSelector((state) => state.drawMaps);

  useEffect(() => {
    let hasLoaded = false;

    const handleGeeLoaded = () => {
      if (hasLoaded) return;
      hasLoaded = true;
      console.log("Evento GEE recibido, cargando muestras...");
      fetchExistingSamples();
    };

    // Escucha inicial
    window.addEventListener("gee-layer-loaded", handleGeeLoaded);

    // Si ya está el tile, actúa inmediatamente
    if (drawMap) {
      handleGeeLoaded();
    }

    return () => {
      window.removeEventListener("gee-layer-loaded", handleGeeLoaded);
    };
  }, [drawMap]); 

  // Handle File Change - Carga de Muestras
  const handleFileChange = (event) => {
    setFile(event.target.files[0]);
    handleFileUpload(event);
  };

  // Handle Submit - Procesa la selección del atributo
  const handleSubmit = async () => {
    formData.append("property_selection", attributeType);
    try {
      const responseFile = await apiClient.post(
        `/projects/${projectId}/upload-sampling/${dataFile.id}/properties/`,
        formData,
        { headers: { "Content-Type": "multipart/form-data" } }
      );
      if (responseFile?.data) {
        let gd = responseFile.data["grouped_data"];
        setGroupedData(gd);
        setShowPopup(false);
      } else {
        throw new Error("Respuesta inválida del servidor.");
      }
    } catch (error) {
      showAlert("Error", "Error al intentar cargar las muestras: " + error, () => {});
    }
  };

  // Handle File Upload - Envía el archivo al servidor
  const handleFileUpload = async (event) => {
    const selectedFile = event.target.files[0];
    if (!selectedFile) return;

    const fileExtension = selectedFile.name.split(".").pop().toLowerCase();
    if (!["shp", "zip", "json"].includes(fileExtension)) {
      alert("Formato no soportado. Usa un archivo .shp, .json o .zip");
      return;
    }

    setFile(selectedFile);
    const formData = new FormData();
    formData.append("sampling_file", selectedFile);

    try {
      const responseFile = await apiClient.post(
        `/projects/${projectId}/upload-sampling/`,
        formData,
        { headers: { "Content-Type": "multipart/form-data" } }
      );
      console.log("responseFile", responseFile);
      if (responseFile?.data) {
        const properties = responseFile.data.properties;
        const data = responseFile.data;

        setGroupedData([]);
        setSamples([]);
        setAttributes(properties);
        setDataFile(data);
        setShowPopup(true);
      } else {
        throw new Error("Respuesta inválida del servidor.");
      }
    } catch (error) {
      console.log(error);
      showAlert("Error", "Error al cargar el archivo." + error, () => {});
    }
  };

  // Handle Updated Sample - Actualiza una muestra existente
  const handleUpdatedSample = async () => {
    // 1) Validaciones básicas
    if (editingIndex == null || !samples[editingIndex]) {
      showAlert("Error", "No hay ninguna muestra seleccionada para actualizar.", () => {});
      return;
    }
  
    // 2) Toma la muestra y aplica los cambios del formulario
    const current = samples[editingIndex];
    const updated = {
      ...current,
      class_name: sampleName,
      color: sampleColor,
    };
  
    // 3) Construye el payload plano
    const payload = {
      class_name: updated.class_name,
      color: updated.color,
      sampling_geojson: updated.sampling_geojson ?? null, // puede ser null si aún no dibujaste
      sampling_options: 2, // ajusta si corresponde
      properties: ["clase"],
    };
  
    try {
      dispatch(setIsLoading(true));
  
      let response;
      const hasId = !!updated.id;
  
      if (hasId) {
        // ACTUALIZAR
        response = await apiClient.put(
          `/projects/${projectId}/sampling/${updated.id}/`,
          payload,
          { headers: { "Content-Type": "application/json" } }
        );
      } else {
        // CREAR
        response = await apiClient.post(
          `/projects/${projectId}/sampling/`,
          payload,
          { headers: { "Content-Type": "application/json" } }
        );
      }
  
      if (!response?.data) {
        showAlert("Error", "Respuesta inválida del servidor.", () => {});
        return;
      }
  
      // 4) Refresca el array local con lo que devuelve el backend
      const saved = response.data;
      const next = [...samples];
      next[editingIndex] = {
        ...saved,
        points: saved.sampling_geojson?.coordinates?.length || 0,
        status: true,
      };
      setSamples(next);
  
      showAlert(
        "Éxito",
        hasId ? "Muestra actualizada correctamente" : "Muestra creada correctamente",
        () => {}
      );
    } catch (err) {
      console.error("Error al actualizar/crear:", err.response?.data || err);
      const msg = err.response?.data?.detail || "Hubo un problema al guardar la muestra.";
      showAlert("Error", msg, () => {});
    } finally {
      dispatch(setIsLoading(false));
      setEditingIndex(null);
      setShowSampleForm(false);
      // si quieren dejar activo el dibujo, quiten esta línea
      dispatch(setActiveOptionsMaps({ module: "sampling", isActive: true }));
    }
  };

  // Handle Add Sample - Crea una nueva muestra (NO activa el modo dibujo)
  const handleAddSample = () => {
    if (!sampleName || !sampleColor) {
      showAlert("Error", "Debes ingresar nombre y color", () => {});
      return;
    }

    const newSample = {
      class_name: sampleName,
      color: sampleColor,
      points: 0,
      status: true,
      sampling_geojson: null,
    };

    const newSamples = [...samples, newSample];
    setSamples(newSamples);
    setShowSampleForm(false);
    setSampleName("");
    setSampleColor(null);
    setSampleIndex(newSamples.length - 1);

    // Aquí solo se agrega la muestra; no se activa el modo dibujo.
    // window.currentSampleInfo y el dispatch para activar el dibujo se han eliminado.
  };

  // Handle Edit Sample - Prepara la edición de una muestra
  const handleEditSample = (index, sample) => {
    let payload = { class_name: samples[index].class_name, color: samples[index].color, ...sample };
    setSampleData(payload);
    setSampleName(samples[index].class_name);
    setSampleColor(samples[index].color);
    setEditingIndex(index);
    setShowSampleForm(true);
  };

  // Handle Checkbox Change - Alterna la visibilidad de la muestra en el mapa
  const handleCheckboxChange = (index, sample) => {
    const updatedSamples = samples.map((s, i) =>
      i === index ? { ...s, status: !s.status } : s
    );
    setSamples(updatedSamples);
  
    // Recopila solo aquellas muestras que tienen checkbox activo y que ya tienen geometría
    const activeSamples = updatedSamples.filter(
      (s) => s.status && s.sampling_geojson
    );
  
    // Despacha una acción con la lista de muestras activas.
    // Puedes adaptar la estructura que uses en setGeojson según tus necesidades.
    dispatch(setGeojson({ project_id: projectId, data: activeSamples, add_layers: true }));
  }

  // Handle Disable Sample - Elimina la muestra de la lista
  const handleDisableSample = (sampleIndex) => {
    if (sampleIndex !== null) {
      setSamples(samples.filter((_, index) => index !== sampleIndex));
    }
    console.log("sampleIndex", sampleIndex);
    setShowSampleForm(false);
    setSampleIndex(null);
  };

  // backSection - Retrocede al menú principal
  const backSection = () => {
    setOption("");
  };

  // Handle Save Icon - Al presionar el ícono de guardar se desactiva el modo dibujo
  const handleSaveIcon = async (index) => {
    const sample = samples[index];
    // Verificar que exista una geometría en la muestra.
    if (!sample.sampling_geojson) {
      showAlert("Error", "No hay geometría para guardar.", () => {});
      return;
    }
    // Verificar que la muestra esté seleccionada (checkbox activo).
    if (!sample.status) {
      showAlert("Error", "La muestra no está seleccionada. Por favor, selecciónala y vuelve a intentarlo.", () => {});
      return;
    }
    
    // Construir el payload únicamente para la muestra seleccionada.
    let payload;
    if (groupedData && groupedData.length > 0) {
      // Caso de archivo cargado: usamos el elemento correspondiente de groupedData.
      payload = [
        {
          sampling_file_id: dataFile.id,
          ...groupedData[index],
          class_name: sample.class_name,
          color: sample.color,
          points: sample.points,
        },
      ];
    } else {
      // Caso de creación manual.
      let finalGeojson = sample.sampling_geojson;
      if (finalGeojson && finalGeojson.type === "FeatureCollection") {
        if (finalGeojson.features.length === 1) {
          // Usamos la geometry de la única feature
          finalGeojson = finalGeojson.features[0].geometry;
        } else if (finalGeojson.features.length > 1) {
          // Dependiendo del tipo, combinamos en MultiPolygon o MultiPoint
          if (finalGeojson.features[0].geometry.type === "Polygon") {
            finalGeojson = {
              type: "MultiPolygon",
              coordinates: finalGeojson.features.map((f) => f.geometry.coordinates),
            };
          } else if (finalGeojson.features[0].geometry.type === "Point") {
            finalGeojson = {
              type: "MultiPoint",
              coordinates: finalGeojson.features.map((f) => f.geometry.coordinates),
            };
          }
        }
      }
      payload = [
        {
          class_name: sample.class_name,
          color: sample.color,
          sampling_options: 2, 
          sampling_geojson: finalGeojson,
          properties: ['clase'],
        },
      ];
    }
    
    console.log("Payload a enviar:", payload);
    
    // (Opcional) Enviamos la geometría para actualizar el store.
    const activeSamples = samples.filter(s => s.status && s.sampling_geojson);
    dispatch(setGeojson({ project_id: projectId, data: activeSamples, add_layers: true }));
    
    try {
      dispatch(setIsLoading(true));
    
      const isNew = !sample.id;
      let response;
    
      // Limpiar campos antes de enviar
      if (sample.sampling_geojson && sample.sampling_geojson._leaflet_id) {
        delete sample.sampling_geojson._leaflet_id;
      }
    
      const payload = {
        class_name: sample.class_name,
        color: sample.color,
        sampling_options: 2,
        sampling_geojson: sample.sampling_geojson,
        properties: ["clase"]
      };
    
      if (isNew) {
        response = await apiClient.post(
          `/projects/${projectId}/sampling/`,
          payload, // POST espera array
          { headers: { "Content-Type": "application/json" } }
        );
      } else {
        console.log("Payload PUT a enviar:", payload);
        response = await apiClient.put(
          `/projects/${projectId}/sampling/${sample.id}/`,
          payload, // PUT espera objeto plano
          { headers: { "Content-Type": "application/json" } }
        );
      }
    
      console.log("Respuesta del servidor:", response);
    
      if (response.data) {
        const savedSample = response.data;
    
        const updatedSample = {
          ...savedSample,
          points: savedSample.sampling_geojson?.coordinates?.length || 0,
        };
    
        let newSamples = [...samples];
        newSamples[index] = updatedSample;
        setSamples(newSamples);
    
        showAlert("Éxito", isNew ? "Muestreo guardado exitosamente" : "Muestra actualizada", () => {});
        if (typeof onModuleComplete === "function") {
          onModuleComplete();
        }
      } else {
        showAlert("Error", "Respuesta inválida del servidor", () => {});
        return;
      }
    } catch (error) {
      console.error("Error al guardar los datos:", error.response?.data || error);
      showAlert("Error", "Hubo un problema al guardar el muestreo.", () => {});
    } finally {
      dispatch(setIsLoading(false));
    }
        
    
    // Desactivar el modo dibujo y limpiar la muestra activa.
    dispatch(setActiveOptionsMaps({ module: "sampling", isActive: false }));
    window.currentSampleInfo = null;
    setActiveDrawingSample(null);
  }; 
  
  // Handle Enable Drawing - Activa el modo dibujo para la muestra si no está ya activo
  const handleEnableDrawing = (index) => {
    if (activeDrawingSample === index) return; // Si ya está activo para esta muestra, no hacer nada
    setActiveDrawingSample(index);
    window.currentSampleInfo = {
      sampleIndex: index,
      color: samples[index].color,
    };
    // Se activa el modo dibujo; si no hay tipo definido, se asume "polygon"
    dispatch(setActiveOptionsMaps({ module: "sampling", isActive: true, sampleType: sampleType || "polygon" }));
  };

  /**
	 * Método para eliminar samples de la lista
	 * @param {*} index 
	 */
  const handleDeleteSample = (index) => {
    const sampleToDelete = samples[index];
  
    confirmAlert({
      message: "Estás a punto de eliminar una muestra, ¿Desea eliminar la muestra?",
      buttons: [
        {
          label: "Eliminar",
          onClick: async () => {
            try {
              // Si existe en BD, elimina en el backend
              if (sampleToDelete?.id) {
                await apiClient.delete(
                  `/projects/${projectId}/sampling/${sampleToDelete.id}/`,
                  { headers: { "Content-Type": "application/json" } }
                );
              }
  
              // Siempre: borra del estado local
              const updatedSamples = samples.filter((_, i) => i !== index);
              setSamples(updatedSamples);
  
              // Quita la geometría del mapa (si había)
              if (sampleToDelete?.class_name) {
                window.dispatchEvent(
                  new CustomEvent("geometry-deleted", {
                    detail: { class_name: sampleToDelete.class_name },
                  })
                );
              }
  
              // Re-sincroniza las capas activas en el mapa
              const activeSamples = updatedSamples.filter(
                (s) => s.status && s.sampling_geojson
              );
              dispatch(setGeojson({
                project_id: projectId,
                data: activeSamples,
                add_layers: true
              }));
  
              // Si ya no quedan muestras, desbloquea opciones y cierra formularios
              if (updatedSamples.length === 0) {
                setSamplingOptionsId(null);
                setLockedSampleType(null);
                setOption("");
                setShowSampleForm(false);
                setShowSampleTypeDialog(false);
              }
            } catch (error) {
              console.error("Error al eliminar la muestra:", error);
            }
          },
        },
        { label: "Cancelar", onClick: () => {} },
      ],
    });
  };  
  
  const handleDownload = async () => {
    try {
      const response = await apiClient.get(`/projects/${projectId}/download-sampling/`);
      if (response.data && response.data.download_url) {
        const fileUrl = `http://127.0.0.1:8000${response.data.download_url}`;
        // Crear un elemento <a> invisible y asignarle el atributo download
        const link = document.createElement('a');
        link.href = fileUrl;
        // Extraer el nombre del archivo de la URL, o asignar un nombre fijo
        link.download = fileUrl.substring(fileUrl.lastIndexOf('/') + 1);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      } else {
        showAlert("Error", "No se encontró la URL de descarga", () => {});
      }
    } catch (error) {
      console.error("Error al descargar las muestras:", error);
      showAlert("Error", "Error al descargar las muestras", () => {});
    }
  };  

		/**
	 * # Guardar Muestra
	 * Se encarga de guardar las muestras en la bases de datos
	 * y asignarles atributos adicionales. Al cargar el archivo,
	 * este genera las muestras las cuales carga en el front, las cuales se pueden modificar,
	 * al consultar el servicio post reemplazan a las antiguas muestras agregando nueavos atributos
	 * como id, etc.
	 *
	 * @return
	 * 

* {
	 * 	"message": "Sampling data saved successfully.",
	 * 	"saved_sampling_data": [
	 * 		{
	 * 			"id": 2,
	 * 			"class_name": "0",
	 * 			"color": "#4387d2",
	 * 			"scale": null,
	 * 			"sampling_options": 1,
	 * 			"sampling_geojson": {
	 * 				"type": "MultiPolygon",
	 * 				"coordinates": [...]
	 * 			},
	 * 			"created_at": "2025-03-19T22:59:22.951866Z",
	 * 			"properties": ["clase"]
	 * 			}
	 * 		]
	 * 	}
	 *


	 */


  return (
    <>
      <div className="container-module">
        {option !== "" && (
          <div className="d-flex align-items-center justify-content-space-around">
            <div>
              <button
                className="btn-back mx-2 d-flex justify-content-center align-items-center"
                onClick={() => backSection()}
              >
                <FaChevronLeft />
              </button>
            </div>
            <div>
              {option === "muestras" && (
                <h6 className="card-title">
                  <FaFileUpload /> Cargar Archivo de Muestras
                </h6>
              )}
              {option === "crear" && (
                <h6 className="card-title">
                  <FaLocationArrow /> Crear y/o editar muestras
                </h6>
              )}
            </div>
          </div>
        )}

        <div className="row justify-content-center">
        {option === "" && (
          <>
            {/* Botón para subir archivo */}
            <div
              className="card text-center cursor-pointer col-10 mb-2"
              onClick={() => samplingOptionsId !== 2 && setOption("muestras")}
              style={{
                width: "18rem",
                cursor: samplingOptionsId === 2 ? "not-allowed" : "pointer",
                opacity: samplingOptionsId === 2 ? 0.5 : 1,
              }}
            >
              <div className="card-body">
                <h6 className="card-title mt-2">
                  <FaFileUpload /> Cargar Archivo de Muestras
                </h6>
                <p className="card-text">
                  Sube un archivo con datos de muestras existentes en formato .shp/.json.
                </p>
              </div>
            </div>

            {/* Botón para crear nuevas muestras */}
            <div
              className="card text-center cursor-pointer col-12 mb-3"
              onClick={() => samplingOptionsId !== 1 && setShowSampleTypeDialog(true)}
              style={{
                width: "18rem",
                cursor: samplingOptionsId === 1 ? "not-allowed" : "pointer",
                opacity: samplingOptionsId === 1 ? 0.5 : 1,
              }}
            >
              <div className="card-body">
                <h6 className="card-title mt-2">
                  <FaLocationArrow /> Crear y/o editar muestras
                </h6>
                <p className="card-text">
                  Dibuja y clasifica nuevos puntos de muestreo en el mapa.
                </p>
              </div>
            </div>
          </>
        )}

        </div>

        {/* Popup para seleccionar el tipo de muestra */}
        {showSampleTypeDialog && (
          <div className="popup">
          <div className="popup-content">
            {/* Contenedor en flex para alinear la flecha y el título en la misma fila */}
            <div className="d-flex align-items-center" style={{ gap: '1rem' }}>
              <button
                className="btn-back"
                onClick={() => setShowSampleTypeDialog(false)}
              >
                <FaChevronLeft />
              </button>
              <h6 className="popup-label mb-0">Selecciona el tipo de muestra:</h6>
            </div>
            {/* Separación extra antes de los botones (opcional) */}
            <div className="row justify-content-center mt-3">
              <div className="col-12 col-sm-6 col-md-4">
                <div className="d-grid gap-2">
                  <button
                    disabled={lockedSampleType && lockedSampleType !== "polygon"}
                    onClick={() => {
                      setSampleType("polygon");
                      setShowSampleTypeDialog(false);
                      setOption("crear");
                    }}
                  >
                    Polígonos
                  </button>
                  <button
                    disabled={lockedSampleType && lockedSampleType !== "points"}
                    onClick={() => {
                      setSampleType("points");
                      setShowSampleTypeDialog(false);
                      setOption("crear");
                    }}
                  >
                    Puntos
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>        
        )}
        {option === "muestras" && (
          <>
            <div>
              <input
                type="file"
                id="fileInput"
                onChange={handleFileChange}
                accept=".zip, .shp, .json"
                style={{ display: "none" }}
              />
              <div
                className="card file-upload-card text-center"
                onClick={() => document.getElementById("fileInput").click()}
                style={{ cursor: "pointer", width: "18rem" }}
              >
                <div className="card-body">
                  <p className="p-0 m-0">
                    <strong>
                      {file?.name ? "Archivo seleccionado: " : " Selecciona archivo "}
                    </strong>
                    <span className="text-muted">{file?.name}</span>
                  </p>
                </div>
              </div>
            </div>
            <h6 className="text-center">
              <small>Formatos soportados .json, .geojson, .zip</small>
            </h6>
          </>
        )}

        {showPopup && (
          <div className="popup">
            <div className="popup-content">
              <p className="alert alert-dark">
                Selecciona el atributo que indica las clases de muestreo
              </p>
              <div className="row justify-content-center">
                <div className="col-6">
                  <div className="col-12 btn btn-secondary gray-main">
                    <p className="p-0 m-0">
                      {file?.name} loremloremloremlorem
                    </p>
                  </div>
                  <div className="col-12 my-1">
                    <span>Seleccionar Atributo:</span>
                    <select
                      className="my-2 form-select form-select-sm"
                      onChange={(e) => setAttributeType(e.target.value)}
                      value={attributeType}
                    >
                      <option value="clases" disabled selected>
                        Selecciona atributo
                      </option>
                      {attributesList.map((attribute) => (
                        <option key={attribute} value={attribute}>
                          {attribute}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="col-6 row justify-content-center">
                  <div className="col-12 d-grid gap-2 my-1">
                    <button onClick={handleSubmit}>Aceptar</button>
                  </div>
                  <div className="col-12 d-grid gap-2 my-1">
                    <button onClick={() => setShowPopup(false)}>
                      Cancelar
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {showSampleForm && (
          <div className="popup">
            <div className="popup-content">
              <div className="row justify-content-center">
                <div className="col-12 text-start">
                  <label htmlFor="nameInput" className="form-label">
                    Nombre de la Clase
                  </label>
                  <input
                    type="text"
                    id="nameInput"
                    placeholder="Nombre"
                    className="form-control form-control-sm"
                    value={sampleName || ""}
                    onChange={(e) => setSampleName(e.target.value)}
                  />
                </div>
                <div className="col-12">
                  <label htmlFor="colorInput" className="form-label">
                    Color
                  </label>
                  <br />
                  <div className="row justify-content-center">
                    <div className="col-4">
                      <input
                        type="color"
                        id="colorInput"
                        value={sampleColor || ""}
                        onChange={(e) => setSampleColor(e.target.value)}
                      />
                    </div>
                    <div className="col-8 p-0">
                      <input
                        type="text"
                        className="form-control form-control-sm"
                        id="colorInput"
                        value={sampleColor || ""}
                        onChange={(e) => setSampleColor(e.target.value)}
                      />
                    </div>
                  </div>
                </div>
                <div className="col-12">
                  <div className="buttons">
                    {(option === "crear" ||
                      (samples?.[editingIndex] &&
                        !samples[editingIndex]?.id)) && (
                      <button onClick={handleAddSample}>Aceptar</button>
                    )}
                    <button onClick={handleUpdatedSample}>
                      Actualizar Muestra
                    </button>
                    <button
                      className="btn-cancel"
                      onClick={() => setShowSampleForm(false)}
                    >
                      Cancelar
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {option !== "" && (
          <>
            <div className="sample-list mx-2">
              {samples.map((sample, index) => (
                <div key={index} className="sample-item my-1 mx-3">
                  <div className={`row align-items-center justify-content-center ${sample.status ? "active-group" : ""}`}>
                    <div className="col-1">
                      <div className="form-check d-flex justify-content-center align-items-center">
                        <input
                          className="form-check-input"
                          type="checkbox"
                          checked={!!sample.status}
                          onChange={() => handleCheckboxChange(index, sample)}
                          id={`flexCheck-${index}`}
                        />
                        <div className="color-box" style={{ backgroundColor: sample.color }} />
                      </div>
                    </div>

                    <div className="col-3">
                      <span>{sample.class_name}</span>
                    </div>

                    <div className="col-1">
                      <span className="badge btn btn-dark">
                        {sample.points ? sample.points : 0} pts
                      </span>
                    </div>

                    {/* === Iconos solo si NO estamos en "muestras" === */}
                    {option !== "muestras" && (
                      <>
                        <div className="col-1">
                          <button className="btn btn-light" onClick={() => handleEditSample(index, sample)}>
                            <FaCog />
                          </button>
                        </div>
                        <div className="col-1">
                          <button className="btn btn-light" onClick={() => handleEnableDrawing(index)}>
                            <FaPencilAlt />
                          </button>
                        </div>
                        <div className="col-1">
                          <button className="btn btn-light" onClick={() => handleSaveIcon(index)}>
                            <FaSave />
                          </button>
                        </div>
                        <div className="col-1">
                          <button className="btn btn-light" onClick={() => handleDeleteSample(index)}>
                            <FaTrashAlt />
                          </button>
                        </div>
                      </>
                    )}
                  </div>
                </div>
              ))}

            </div>
          </>
        )}

        {option === "crear" && (
          <button onClick={() => setShowSampleForm(true)}>
            + Agregar Nueva Muestra
          </button>
        )}
        {(option === "muestras" || option === "crear") && (
          <button onClick={handleDownload}>Descargar Muestras</button>
        )}
      </div>
    </>
  );
};

export default SamplingModule;
