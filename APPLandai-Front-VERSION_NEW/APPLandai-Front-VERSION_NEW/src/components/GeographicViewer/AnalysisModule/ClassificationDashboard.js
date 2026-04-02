import React, { useEffect, useState } from "react";
import apiClient from "../../Tokens/apiClient";
import { useParams } from "react-router-dom";
import "./ClassificationDashboard.css";
import { FaChevronLeft } from "react-icons/fa";
import Plot from 'react-plotly.js';

const ClassificationDashboard = () => {
  const { projectId } = useParams();
  const [samples, setSamples] = useState([]);
  const [selectedClasses, setSelectedClasses] = useState([]);
  const [selectedBands, setSelectedBands] = useState([]);
  const [availableBands, setAvailableBands] = useState([]);
  const [resultados, setResultados] = useState(null);
  const [showModal, setShowModal] = useState(false);
  const [defaultBandNames, setDefaultBandNames] = useState([]);
  const [bandLimitError, setBandLimitError] = useState(false);


  useEffect(() => {
    const fetchInitialData = async () => {
      try {
        const res = await apiClient.get(`/projects/${projectId}/initial-dashboard-data/`);
  
        // Procesar muestras
        setSamples(
          res.data.samples?.map((s) => {
            const geo = s.sampling_geojson;
            let points = 0;
            if (geo) {
              if ((geo.type === "MultiPolygon" || geo.type === "MultiPoint") && Array.isArray(geo.coordinates)) {
                points = geo.coordinates.length;
              } else if (geo.type === "Polygon" || geo.type === "Point") {
                points = 1;
              }
            }
            return { ...s, points };
          }) || []
        );
  
        // Guardar defaultBandNames (solo para mostrar como texto)
        const defaultBandNames = res.data.default_bands || [];
        setDefaultBandNames(defaultBandNames);

        // Combinar bandas: análisis + por defecto (sin duplicados)
        const analysisBands = res.data.bands || [];

        const allBands = [
          ...analysisBands,
          ...defaultBandNames
            .filter((name) => !analysisBands.some((b) => b.name === name))
            .map((name, idx) => ({
              id: `default-${idx}`,
              name,
              isDefault: true,
            })),
        ];

        setAvailableBands(allBands);
        setSelectedBands([]);


  
      } catch (error) {
        console.error("Error cargando datos iniciales:", error);
      }
    };
  
    fetchInitialData();
  }, [projectId]);  

  const uniqueClasses = [...new Set(samples.map((s) => s.class_name))];

  const toggleClass = (className) => {
    setSelectedClasses((prev) =>
      prev.includes(className) ? prev.filter((c) => c !== className) : [...prev, className]
    );
  };

  const toggleBand = (bandId) => {
    if (selectedBands.includes(bandId)) {
      setSelectedBands(selectedBands.filter((b) => b !== bandId));
      setBandLimitError(false); // Limpiar error al quitar
    } else if (selectedBands.length < 4) {
      setSelectedBands([...selectedBands, bandId]);
      setBandLimitError(false);
    } else {
      setBandLimitError(true); // Mostrar error si supera el límite
    }
  };
  
  const handleOpenModal = () => {
    setShowModal(true);
  };

  const handleConfirmModal = async () => {
    setShowModal(false);
  
    // Filtrar bandas reales (evitar IDs erróneos)
    const validSelectedBands = selectedBands.filter((b) => !String(b).startsWith("default"));
  
    try {
      const res = await apiClient.post(`/projects/${projectId}/generate-analyses/`, {
        selected_classes: selectedClasses,
        selected_bands: validSelectedBands,
      });
      setResultados(res.data);
    } catch (error) {
      console.error("Error generando análisis:", error);
    }
  };

  return (
    <div className="analysis-module">
      <div className="container p-4 classification-dashboard">
        <div className="d-flex justify-content-between mb-4">
          <button className="btn btn-secondary" onClick={handleOpenModal}>
            Generar Análisis
          </button>
          <button className="btn btn-secondary" onClick={() => alert("Funcionalidad de reporte pendiente")}>
            Generar Reporte
          </button>
        </div>
        {/* Modal */}
        {showModal && (
          <div className="popup">
            <div className="popup-content">
              <div className="d-flex align-items-center" style={{ gap: '1rem' }}>
                <button
                  className="btn-back"
                  onClick={() => setShowModal(false)}
                  title="Cerrar"
                >
                  <FaChevronLeft />
                </button>
                <h6 className="popup-label mb-0">Resumen de selección:</h6>
              </div>
              {/* Clases a analizar */}
              <div className="form-group mt-3">
                <label><strong>Clases a analizar</strong></label>
                <select
                  className="form-select"
                  value=""
                  onChange={(e) => {
                    const value = e.target.value;
                    if (value && !selectedClasses.includes(value)) {
                      setSelectedClasses((prev) => [...prev, value]);
                    }
                  }}
                >
                  <option value="">Seleccione una clase...</option>
                  {uniqueClasses.map((className) => (
                    <option key={className} value={className}>
                      {className}
                    </option>
                  ))}
                </select>
                <ul className="mt-2 list-selected">
                  {selectedClasses.map((cls) => (
                    <li key={cls}>
                      <span>{cls}</span>
                      <button
                        className="remove-x"
                        onClick={() =>
                          setSelectedClasses((prev) => prev.filter((c) => c !== cls))
                        }
                      >
                        ❌
                      </button>
                    </li>
                  ))}
                </ul>
                {selectedClasses.length < 2 && (
                  <small className="text-danger">Selecciona al menos 2 clases.</small>
                )}
              </div>

              {/* Bandas a procesar */}
              <div className="form-group mt-3">
                <label><strong>Bandas a procesar</strong></label>
                <select
                  className="form-select"
                  value=""
                  onChange={(e) => {
                    const value = e.target.value;
                    if (value) toggleBand(value);
                  }}
                >
                  <option value="">Seleccione una banda...</option>
                  {availableBands.map((band) => (
                    <option key={band.id} value={band.id}>
                      {band.name}
                    </option>
                  ))}
                </select>

                <ul className="mt-2 list-selected">
                  {selectedBands.map((bId) => {
                    const band = availableBands.find((b) => String(b.id) === String(bId));
                    return (
                      <li key={bId}>
                        <span>{band?.name}</span>
                        <button
                          className="remove-x"
                          onClick={() =>
                            setSelectedBands((prev) => prev.filter((b) => b !== bId))
                          }
                        >
                          ❌
                        </button>
                      </li>
                    );
                  })}
                </ul>

                {bandLimitError && (
                  <small className="text-danger">Solo puedes seleccionar hasta 4 bandas.</small>
                )}

              </div>

              {/* Botón confirmar */}
              <div className="text-end mt-3">
                <button
                  onClick={handleConfirmModal}
                  disabled={selectedBands.length === 0 || selectedClasses.length < 2}
                >
                  Generar
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Gráficos (vacios o llenos) */}
        <div className="container mt-3">
          <h2 className="text-center fw-bold mb-4">Resultados del Análisis</h2>

              {/* Muestras por clase */}
              <div className="mt-3">
                <label><strong>Número de Muestras por Clase</strong></label>
                  <ul style={{ paddingLeft: '1.5rem' }}>
                    {uniqueClasses.map((className) => {
                      const count = samples
                        .filter((s) => s.class_name === className)
                        .reduce((acc, s) => acc + (s.points || 0), 0);
                      return (
                        <li key={className} style={{ textAlign: "left" }}>
                          {className}: {count} elementos
                        </li>
                      );
                    })}
                  </ul>
              </div>
              <div className="card mb-5">
                <div className="card-header">Estadísticas Unibanda</div>
                  <div className="card-body text-center">
                    <div className="row">
                    {resultados?.statistics_image?.length > 0 ? (
                      <div className="row">
                        {resultados.statistics_image.map((plotObj, idx) => {
                          const plotData = typeof plotObj === "string" ? JSON.parse(plotObj) : plotObj;
                          const analysisText = resultados?.statistics_analysis?.[idx] || "Análisis no disponible.";

                          return (
                            <div className="col-md-3 mb-2" key={idx}>
                              <div className="plot-wrapper">
                                <div className="plot-container">
                                  <Plot
                                    data={plotData.data}
                                    layout={{
                                      ...plotData.layout,
                                      autosize: true,
                                      height: 250,
                                      margin: { t: 40, b: 30, l: 40, r: 10 },
                                    }}
                                    config={{ responsive: true }}
                                    style={{ width: '100%', height: '100%' }}
                                    useResizeHandler={true}
                                  />
                                </div>
                              </div>
                              <div className="ia-analysis mt-2">
                                  <small><strong>Análisis IA:</strong></small>
                                  <p className="ia-text">{analysisText}</p>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="placeholder-box">[Estadísticas Unibanda]</div>
                    )}
                    </div>
                  </div>
              </div>
          <div className="card mb-5">
            <div className="card-header">Matriz de Correlación</div>
            <div className="card-body text-center">
              {resultados?.correlation_matrix ? (
                <img src={resultados.correlation_matrix} className="img-fluid" alt="Matriz" />
              ) : (
                <div className="placeholder-box">[Matriz de Correlación]</div>
              )}
            </div>
          </div>

          <div className="row">
            {["scatter_1", "scatter_2"].map((key, i) => (
              <div className="col-md-6 mb-4" key={i}>
                <div className="card h-100">
                  <div className="card-header">Dispersión {i + 1}</div>
                  <div className="card-body text-center">
                    {resultados?.[key] ? (
                      <img src={resultados[key]} className="img-fluid" alt={`Dispersión ${i + 1}`} />
                    ) : (
                      <div className="placeholder-box">[Dispersión {i + 1}]</div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="card mb-5">
            <div className="card-header">Distribución por Densidad</div>
            <div className="card-body text-center">
              {resultados?.density ? (
                <img src={resultados.density} className="img-fluid" alt="Densidad" />
              ) : (
                <div className="placeholder-box">[Distribución por Densidad]</div>
              )}
            </div>
          </div>

          <div className="row">
            {["boxplot_raw", "boxplot_clean"].map((key, i) => (
              <div className="col-md-6 mb-4" key={i}>
                <div className="card h-100">
                  <div className="card-header">
                    {i === 0 ? "Boxplot Inicial" : "Boxplot Sin Outliers"}
                  </div>
                  <div className="card-body text-center">
                    {resultados?.[key] ? (
                      <img src={resultados[key]} className="img-fluid" alt={key} />
                    ) : (
                      <div className="placeholder-box">[{key.replace("_", " ")}]</div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="card mb-5">
            <div className="card-header">Clustering</div>
            <div className="card-body text-center">
              {resultados?.cluster ? (
                <img src={resultados.cluster} className="img-fluid" alt="Cluster" />
              ) : (
                <div className="placeholder-box">[Clustering]</div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ClassificationDashboard;
