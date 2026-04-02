import React, { useState, useEffect } from "react";
import apiClient from "../../Tokens/apiClient";
import "bootstrap/dist/css/bootstrap.min.css";
import "./Satellitemodule.css";
import shp from "shpjs";
import { useDispatch, useSelector } from "react-redux";
import { drawGeojson, setGeojson, setIsLoading, setActiveOptionsMaps } from "../../../actions";
import { useParams } from "react-router-dom";
import { confirmAlert } from "react-confirm-alert";

const SatelliteModule = ({ onDrawingEnabled, onLoadingEmit, onModuleComplete }) => {
  const { projectId } = useParams();
  const [sensors, setSensors] = useState([]);
  const [aoiMethods, setAoiMethods] = useState([]);
  const [mosaicTypes, setMosaicTypes] = useState([]);
  const [additionalVariables, setAdditionalVariables] = useState([]);
  const [selectedSensor, setSelectedSensor] = useState("");

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedVariables, setSelectedVariables] = useState([]);
  const toggleModal = () => setIsModalOpen(!isModalOpen);

  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [selectedAoiMethod, setSelectedAoiMethod] = useState("");
  const [selectedMosaicType, setSelectedMosaicType] = useState("");
  const [error, setError] = useState("");
  const [analysisExists, setAnalysisExists] = useState(false); // Indica que ya existe un análisis previo

  const mapGeojson = useSelector((state) => state.maps);
  const dispatch = useDispatch();
  const disabledVariables = [
    "Tasa de Polarización HH/VV",
    "RVI",
    "HH",
    "HV",
    "Índice de Despolarización (HV/VV + HH)",
    "Tasa de Despolarización HV/HH"
  ];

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

  /**
   * Carga la información relacionada a los sensores y métodos de área de interés.
   */
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [sensorsRes, aoiMethodsRes] = await Promise.all([
          apiClient.get("/sensors/"),
          apiClient.get("/aoi-methods/")
        ]);
        // Filtrar los sensores para no incluir las opciones "PlanetScope" y "Planet Scope NICFI + Sentinel 2"
        const filteredSensors = sensorsRes.data.filter(sensor =>
          sensor.name !== "PlanetScope" && sensor.name !== "Planet Scope NICFI + Sentinel 2"
        );
        setSensors(filteredSensors);
        setAoiMethods(aoiMethodsRes.data);
        dispatch(setActiveOptionsMaps({ module: "satellite", isActive: false }));
      } catch (err) {
        console.error("Error al obtener los datos:", err);
        showAlert("Error", `Error al obtener los datos. ${err}`, () => {});
        setError("No se pudo cargar la información. Verifica la conexión.");
      }
    };
    fetchData();
  }, []);

  /**
   * Carga las Variables Adicionales y los tipos de mosaicos basados en el sensor seleccionado.
   */
  useEffect(() => {
    if (!selectedSensor) return;

    const fetchSensorData = async () => {
      try {
        const [mosaicRes, variablesRes] = await Promise.all([
          apiClient.get(`/sensors/${selectedSensor}/mosaic_types/`),
          apiClient.get(`/sensors/${selectedSensor}/variables/`)
        ]);

        // Filtrar las variables adicionales que no se deben mostrar
        const filteredVariables = variablesRes.data.filter(
          (variable) => !disabledVariables.includes(variable.name)
        );

        setMosaicTypes(mosaicRes.data);
        setAdditionalVariables(filteredVariables);
      } catch (err) {
        console.error("Error al obtener datos del sensor:", err);
        showAlert("Error", `Error al obtener datos del sensor ${err}`, () => {});
        setError("No se pudo cargar la información del sensor seleccionado.");
      }
    };
    fetchSensorData();
  }, [selectedSensor]);

  /**
   * Recupera el análisis previo (si existe) para prellenar el formulario y actualizar el mapa.
   * Al detectar un análisis previo se bloquea la edición.
   */
  useEffect(() => {
    // Limpiar mapa antes de cargar nuevo análisis
    dispatch(setGeojson({ project_id: null, data: null, file_id: null, color: null }));
    dispatch(drawGeojson(null));
    setSelectedSensor("");
    setDateFrom("");
    setDateTo("");
    setSelectedAoiMethod("");
    setSelectedMosaicType("");
    setSelectedVariables([]);
    setAnalysisExists(false);
  
    const fetchPreviousAnalysis = async () => {
      dispatch(setIsLoading(true));
      try {
        const response = await apiClient.get(`/projects/${projectId}/analyses/`);
        if (!response.data) {
          setAnalysisExists(false);
          return;
        }
  
        const analysis = response.data;
  
        // Prellenar el formulario
        setSelectedSensor(analysis.sensor);
        setDateFrom(analysis.date_from);
        setDateTo(analysis.date_to);
        setSelectedAoiMethod(String(analysis.aoi_method));
        setSelectedMosaicType(String(analysis.mosaic_type));
        setSelectedVariables(analysis.additional_variables || []);
        setAnalysisExists(true);
  
        if (analysis.aoi_geojson) {
          dispatch(setGeojson({
            project_id: projectId,
            data: analysis.aoi_geojson,
            file_id: null
          }));
        }
  
        if (analysis.tile_url) {
          dispatch(drawGeojson(analysis.tile_url));
          dispatch(setIsLoading(false));
          onModuleComplete?.(); // Habilita el siguiente módulo si el análisis ya estaba generado
        }
        else {
          // esperar regeneración
          setTimeout(async () => {
            try {
              const refreshed = await apiClient.get(`/projects/${projectId}/analyses/`);
              if (refreshed.data && refreshed.data.tile_url) {
                dispatch(drawGeojson(refreshed.data.tile_url));
              }
            } catch (e) {
              console.error("Error al regenerar tile_url:", e);
            } finally {
              dispatch(setIsLoading(false));
            }
          }, 1500);
        }
      } catch (err) {
        console.error("Error al cargar análisis previo:", err);
        dispatch(setIsLoading(false));
      }
    };
  
    fetchPreviousAnalysis();
  }, [projectId, dispatch]);


  /**
   * Activa las opciones de dibujo según el método de AOI seleccionado.
   */
  const handleAoiMethodChange = (value) => {
    setSelectedAoiMethod(value);
    onDrawingEnabled?.(value === "draw");
    switch (value) {
      case "1":
        dispatch(setActiveOptionsMaps({ module: "satellite", isActive: true }));
        break;
      case "2":
        dispatch(setActiveOptionsMaps({ module: "satellite", isActive: false }));
        break;
      default:
        dispatch(setActiveOptionsMaps({ module: "satellite", isActive: false }));
        break;
    }
  };

  const changeSelectedAoiMethod = (value) => {
    handleAoiMethodChange(value);
  };

  /**
   * Envía la configuración para generar el mosaico.
   */
  const handleSubmit = async () => {
    dispatch(setIsLoading(true));
    if (!selectedSensor || !dateFrom || !dateTo || !selectedAoiMethod || !selectedMosaicType) {
      setError("Faltan datos. Completa todos los campos antes de continuar.");
      return;
    }
    const payload = {
      sensor: selectedSensor,
      additional_variables: selectedVariables,
      date_from: dateFrom,
      date_to: dateTo,
      aoi_method: selectedAoiMethod,
      mosaic_type: selectedMosaicType,
      aoi_geojson: mapGeojson.data,
      aoi_file: mapGeojson.file_id,
      project_id: mapGeojson.project_id
    };
    try {
      onLoadingEmit?.(true);
      const response = await apiClient.post("/projects/" + projectId + "/analyses/", payload);
      const tileUrl = response.data.tile_url;
      console.log("Tile URL devuelto:", tileUrl);
      dispatch(drawGeojson(tileUrl));
      if (tileUrl) {
        onModuleComplete?.(); // Notifica que este módulo se completó
      }
      window.dispatchEvent(new CustomEvent("gee-layer-loaded"));
      onLoadingEmit?.(false);
      dispatch(setIsLoading(false));
    } catch (err) {
      console.error("Error al obtener la capa GEE:", err);
      showAlert("Error", `Error al obtener la capa GEE ${err}`, () => {});
      onLoadingEmit?.(false);
      dispatch(setIsLoading(false));
    }
  };

  // Función para obtener la fecha actual en formato YYYY-MM-DD.
  const getCurrentDate = () => {
    const today = new Date();
    const year = today.getFullYear();
    const month = String(today.getMonth() + 1).padStart(2, "0");
    const day = String(today.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
  };

  /**
   * Define la fecha mínima según el sensor seleccionado.
   */
  const minDate = {
    1: "1982-08-14", // Landsat
    2: "2014-10-03", // Sentinel-1
    3: "2016-06-20", // Sentinel-2
    4: "2016-06-20", // PlanetScope
    5: "2016-06-20"  // Planet Scope NICFI + Sentinel 2
  };

  // La fecha actual es la máxima permitida.
  const currentDate = getCurrentDate();

  // La validación del formulario se basa en que se hayan completado todos los campos.
  const isFormValid =
    selectedSensor &&
    dateFrom &&
    dateTo &&
    selectedAoiMethod &&
    selectedMosaicType &&
    (selectedAoiMethod == 2 ? true : mapGeojson.project_id && mapGeojson.data);

  /**
   * Procesa la carga del archivo y genera el AOI en el mapa.
   */
  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    const fileExtension = file.name.split(".").pop().toLowerCase();

    if (!["shp", "zip", "json", "geojson"].includes(fileExtension)) {
      alert("Formato no soportado. Usa un archivo .shp, .json o .zip");
      return;
    }
    const formData = new FormData();
    formData.append("aoi_file", file);

    const reader = new FileReader();
    reader.onload = async (e) => {
      try {
        let geojsonData;
        if (fileExtension === "json" || fileExtension === "geojson") {
          geojsonData = JSON.parse(e.target.result);
        } else if (fileExtension === "zip" || fileExtension === "shp") {
          geojsonData = await shp(e.target.result);
        }
        if (!geojsonData) {
          alert("Error al procesar el archivo. Asegúrate de que el archivo es válido.");
          return;
        }
        console.log("GeoJSON cargado:", geojsonData);
      } catch (error) {
        console.error("Error procesando el archivo:", error);
        showAlert("Error", `Error procesando el archivo ${error}`, () => {});
        alert("Hubo un error al procesar el archivo. Revisa la consola para más detalles.");
      }
    };

    try {
      const response = await apiClient.post(`/projects/${projectId}/upload-aoi/`, formData, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      if (response) {
        const readerGeojson = { project_id: projectId, data: response.data.aoi_geojson, file_id: response.data.id }
        dispatch(setGeojson(readerGeojson));
        if (fileExtension === "geojson") {
          reader.readAsText(file);
        } else {
          reader.readAsArrayBuffer(file);
        }
        console.log("AOI recibido:", response.data.aoi_geojson);
      } else {
        throw new Error("Respuesta inválida del servidor.");
      }
    } catch (error) {
      console.log(error);
      showAlert("Error", `Procesando error ${error}`, () => {});
    }
  };

  /**
   * Cambia el valor del sensor y reinicia las variables adicionales.
   */
  const changeSelectedSensor = (event) => {
    setSelectedSensor(event);
    setSelectedVariables([]);
  };

  return (
    <fieldset>
      <div className="satellite-module">
        {error && <p className="error-message">{error}</p>}
        <div className="form-group">
          <label>Sensor</label>
          <select className="form-control" onChange={(e) => changeSelectedSensor(e.target.value)} value={selectedSensor}>
            <option value="">Seleccionar sensor</option>
            {sensors.map((sensor) => (
              <option key={sensor.id} value={sensor.id}>
                {sensor.name}
              </option>
            ))}
          </select>
        </div>
        {selectedSensor && (
          <>
            <div className="form-group my-3">
              <label>Variables Adicionales</label>
              <button className="btn btn-secondary mx-2" onClick={toggleModal}>
                {selectedVariables.length === 0 ? "Seleccionar variables" : `${selectedVariables.length} seleccionadas`}
              </button>
              {isModalOpen && (
                <div className="modal fade show d-block" tabIndex="-1" role="dialog">
                  <div className="modal-dialog modal-dialog-centered" role="document">
                    <div className="modal-content">
                      <div className="modal-header d-flex justify-content-between">
                        <h5 className="modal-title">Seleccionar Variables</h5>
                        <button type="button" className="close btn btn-ligth" onClick={toggleModal}>
                          &times;
                        </button>
                      </div>
                      <div className="modal-body">
                        <div className="row">
                          {additionalVariables.map((variable) => (
                            <div className="col-6" key={variable.id}>
                              <div className="form-check tooltip-container">
                                <input
                                  type="checkbox"
                                  className="form-check-input"
                                  id={variable.id}
                                  checked={selectedVariables.includes(variable.id)}
                                  onChange={(e) =>
                                    setSelectedVariables(
                                      e.target.checked
                                        ? [...selectedVariables, variable.id]
                                        : selectedVariables.filter((v) => v !== variable.id)
                                    )
                                  }
                                />
                                <label className="form-check-label" htmlFor={variable.id}>
                                  {variable.name}
                                </label>
                                <span className="tooltip-text">{variable.description}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                      <div className="modal-footer">
                        <button className="btn btn-secondary" onClick={toggleModal}>
                          Cerrar
                        </button>
                        <button className="btn btn-primary" onClick={toggleModal}>
                          Guardar selección
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              )}
              {isModalOpen && <div className="modal-backdrop fade show"></div>}
            </div>
          </>
        )}
        <div className="row">
          <div className="col-md-6">
            <label>Desde</label>
            <div className="input-group">
              <input
                type="date"
                data-date-format="DD MMMM YYYY"
                className="form-control"
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                min={minDate[selectedSensor]}
                placeholder="dd-mm-yyyy"
                max={currentDate}
              />
            </div>
          </div>
          <div className="col-md-6">
            <label>Hasta</label>
            <div className="input-group">
              <input
                type="date"
                data-date-format="DD MMMM YYYY"
                className="form-control"
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                min={minDate[selectedSensor]}
                placeholder="dd-mm-yyyy"
                max={currentDate}
              />
            </div>
          </div>
        </div>
        <div className="form-group">
          <label>Área de Interés</label>
          <select className="form-control" onChange={(e) => changeSelectedAoiMethod(e.target.value)} value={selectedAoiMethod}>
            <option value="">Seleccionar área de interés</option>
            {aoiMethods.map((method) => (
              <option key={method.id} value={method.id}>
                {method.name}
              </option>
            ))}
          </select>
          {selectedAoiMethod === "2" && (
            <input type="file" accept=".zip, .shp, .json, .geojson" onChange={handleFileUpload} className="form-control-file mt-2" />
          )}
        </div>
        {selectedSensor && (
          <div className="form-group">
            <label>Tipo de Mosaico</label>
            <select className="form-control" onChange={(e) => setSelectedMosaicType(e.target.value)} value={selectedMosaicType}>
              <option value="">Seleccionar tipo de mosaico</option>
              {mosaicTypes.map((type) => (
                <option key={type.id} value={type.id}>
                  {type.name}
                </option>
              ))}
            </select>
          </div>
        )}
        <button className={`btn btn-primary w-100 mt-3`} onClick={handleSubmit} disabled={!isFormValid}>
          Generar Mosaico
        </button>
      </div>
    </fieldset>
  );
};

export default SatelliteModule;
