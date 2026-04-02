import React from "react";
import { FaChevronLeft } from "react-icons/fa";

const IntroModal = ({ processType, onGenerate, onSkip }) => {
  return (
    <div className="container-module">
      <div className="popup">
        <div className="popup-content">
          <div className="d-flex align-items-center" style={{ gap: "1rem" }}>
            <button className="btn-back" onClick={onSkip}>
              <FaChevronLeft />
            </button>
            <h6 className="popup-label mb-0">Análisis del proyecto</h6>
          </div>

          <div className="mt-3">
            {processType === 1 ? (
              <>
                <p>
                  Este proceso le permite analizar estadísticamente las muestras
                  generadas para su clasificación y/o segmentación.
                </p>
                <p>
                  Dispondrá de un dashboard que le indica el comportamiento de sus
                  muestras con respecto a las bandas espectrales escogidas.
                </p>
              </>
            ) : (
              <>
                <p>
                  Este proceso le permite analizar estadísticamente las muestras
                  generadas para el proceso de detección de objetos.
                </p>
                <p>
                  Dispondrá de un dashboard que le indica el comportamiento y
                  disposición de sus muestras.
                </p>
              </>
            )}

            <div className="row justify-content-center mt-3">
              <div className="col-12 col-sm-6 col-md-4">
                <div className="d-grid gap-2">
                  <button onClick={onGenerate}>Generar Análisis</button>
                  <button onClick={onSkip}>Omitir</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};


export default IntroModal;
