import React, { useState, useEffect, useRef } from "react";
import { useParams } from "react-router-dom";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "leaflet-draw/dist/leaflet.draw.css";
import "leaflet-draw";
import "leaflet.fullscreen";
import "./Map.css";
import { setGeojson } from "../../../actions";
import { useDispatch, useSelector } from "react-redux";
import Sidebar from "../../Sidebar";
import { MdOutlineFullscreen } from "react-icons/md";

function toNumber(x) {
  const n = Number(x);
  return Number.isFinite(n) ? n : undefined;
}

// ¿n está en [min, max]?
function inRange(n, min, max) {
  return Number.isFinite(n) && n >= min && n <= max;
}

/**
 * Convierte un par cualquiera a [lng, lat] con reglas conservadoras:
 * - Acepta [lng, lat] si lng ∈ [-180,180] y lat ∈ [-90,90].
 * - Si detecta [lat, lng] (lat ∈ [-90,90] y lng ∈ [-180,180]) lo invierte.
 * - Corrige patrón [lng, undefined, lat].
 * - Si no cuadra, retorna null.
 */
function toLngLatSafe(pair) {
  if (!Array.isArray(pair) || pair.length < 2) return null;

  let a = toNumber(pair[0]); // puede ser lng o lat
  let b = toNumber(pair[1]); // puede ser lat o lng
  const c = toNumber(pair[2]); // alt opcional

  // Corrige [lng, undefined, lat]
  if (b === undefined && Number.isFinite(c)) {
    b = c;
  }
  if (a === undefined || b === undefined) return null;

  const looksLngLat = inRange(a, -180, 180) && inRange(b, -90, 90);
  const looksLatLng = inRange(a, -90, 90) && inRange(b, -180, 180);

  if (looksLngLat) return [a, b];      // ya está bien
  if (looksLatLng) return [b, a];      // invertir

  // Si no es claramente ninguno, mejor no arriesgar
  return null;
}

/**
 * Limpia Point/MultiPoint:
 * - Estándar: [lng, lat]
 * - Elimina puntos inválidos.
 */
function prunePointGeometry(geom) {
  if (!geom?.type) return null;

  if (geom.type === "Point") {
    const p = toLngLatSafe(geom.coordinates);
    return p ? { type: "Point", coordinates: p } : null;
  }

  if (geom.type === "MultiPoint") {
    const cleaned = (geom.coordinates || [])
      .map(toLngLatSafe)
      .filter(Boolean);
    return cleaned.length ? { type: "MultiPoint", coordinates: cleaned } : null;
  }

  return geom; // no tocar polígonos/líneas
}

function fixFeaturePointLike(f) {
  if (!f?.geometry?.type) return null;
  const g = f.geometry;

  if (g.type === "Point") {
    const p = toLngLatSafe(g.coordinates);
    return p ? { ...f, geometry: { type: "Point", coordinates: p } } : null;
  }

  if (g.type === "MultiPoint") {
    const cleaned = (g.coordinates || []).map(toLngLatSafe).filter(Boolean);
    return cleaned.length
      ? { ...f, geometry: { type: "MultiPoint", coordinates: cleaned } }
      : null;
  }
  return f;
}

function toFeatureCollectionSafe(raw) {
  if (!raw) return { type: "FeatureCollection", features: [] };

  if (raw.type === "FeatureCollection") {
    const feats = (raw.features || []).map(fixFeaturePointLike).filter(Boolean);
    return { type: "FeatureCollection", features: feats };
  }

  if (raw.type === "Feature") {
    const f = fixFeaturePointLike(raw);
    return { type: "FeatureCollection", features: f ? [f] : [] };
  }

  // Si es Geometry, la envolvemos en Feature
  const f = fixFeaturePointLike({ type: "Feature", geometry: raw, properties: {} });
  return { type: "FeatureCollection", features: f ? [f] : [] };
}


let lastDrawType = null;
const MapComponent = () => {
  const { projectId } = useParams();

  const mapRef = useRef(null);
  const mapContainerRef = useRef(null);
  const drawnItemsRef = useRef(null);
  const drawControlRef = useRef(null);

  const [geeLayer, setGeeLayer] = useState(null);
  const [currentGeometry, setCurrentGeometry] = useState(null);
  const [geoJsonLayer, setGeoJsonLayer] = useState(null);
  const [overlays, setOverlays] = useState(null);
  const [newLayer, setNewLayer] = useState(null);
  const [layerControl, setLayerControl] = useState(null);
  const [customControlState, setCustomControl] = useState(null);

  const dispatch = useDispatch();
  const mapGeojson = useSelector((state) => state.maps);
  const drawMap = useSelector((state) => state.drawMaps);
  const isLoading = useSelector((state) => state.isLoading);
  const isActiveOptionsMap = useSelector((state) => state.isActiveOptionsMaps);
  const isActiveOptionsMapRef = useRef(isActiveOptionsMap);
  const geoJsonLayersRef = useRef({});
  const drawMapRef = useRef(drawMap);

  useEffect(() => {
    drawMapRef.current = drawMap;
  }, [drawMap]);  

  // Actualiza el ref cada vez que isActiveOptionsMap cambie
  useEffect(() => {
    isActiveOptionsMapRef.current = isActiveOptionsMap;
  }, [isActiveOptionsMap]);

  useEffect(() => {
    console.log("[DBG] mapGeojson(data len):", Array.isArray(mapGeojson?.data) ? mapGeojson.data.length : null);
    if (Array.isArray(mapGeojson?.data)) {
      const first = mapGeojson.data.find(s => s?.sampling_geojson);
      console.log("[DBG] sample example:", first?.class_name, first?.sampling_geojson?.type);
      if (first?.sampling_geojson?.features?.length) {
        console.log("[DBG] first feat coords:", first.sampling_geojson.features[0]?.geometry?.coordinates);
      }
    }
  }, [mapGeojson]);  

  useEffect(() => {
    if (!mapRef.current && mapContainerRef.current) {
      mapRef.current = L.map(mapContainerRef.current, {
        zoomControl: false,
        fullscreenControl:
          isActiveOptionsMap.isActive && isActiveOptionsMap.module === "sampling",
        fullscreenControlOptions: {
          position: "topright",
        },
      }).setView([4.570868, -74.297333], 6);
  
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(mapRef.current);
  
      drawnItemsRef.current = new L.FeatureGroup();
      mapRef.current.addLayer(drawnItemsRef.current);
  
      L.control.zoom({ position: "topright" }).addTo(mapRef.current);
  
      mapRef.current.on(L.Draw.Event.CREATED, (e) => {
        if (geeLayer) {
          mapRef.current.removeLayer(geeLayer);
          setGeeLayer(null);
        }
      
        if (isActiveOptionsMapRef.current.module !== "sampling") {
          drawnItemsRef.current.clearLayers();
        }
      
        const layer = e.layer;
        if (e.layerType === "circlemarker") {
          const c = window.currentSampleInfo?.color || "#ff7800";
          layer.setStyle({
            radius: 6,
            color: "#000",
            weight: 1,
            opacity: 1,
            fill: true,
            fillColor: c,
            fillOpacity: 0.8,
          });
        }
        drawnItemsRef.current.addLayer(layer);
        const geojson = layer.toGeoJSON().geometry;
        setCurrentGeometry(geojson);
      
        console.log("Nueva geometría creada:", JSON.stringify(geojson));
      
        if (isActiveOptionsMapRef.current.module === "sampling") {
          window.dispatchEvent(
            new CustomEvent("sample-geometry-added", {
              detail: { geometry: geojson },
            })
          );
      
          // Volver a activar el modo dibujo automáticamente
          setTimeout(() => {
            const drawControl = drawControlRef.current;
            if (
              lastDrawType &&
              drawControl &&
              drawControl._toolbars?.draw?._modes?.[lastDrawType]
            ) {
              const mode = drawControl._toolbars.draw._modes[lastDrawType];
              if (mode?.handler?.enable) {
                mode.handler.enable(); // Reactiva el modo de dibujo anterior
              }
            }
          }, 200); // Espera corta para evitar conflictos de estado
        } else {
          try {
            let color = window.currentSampleInfo?.color || "#ff7800";
            dispatch(setGeojson({ project_id: projectId, data: geojson, color }));
          } catch (error) {
            console.error(error);
          }
        }
      });
      
  
      mapRef.current.on(L.Draw.Event.DELETED, () => {
        if (geeLayer) {
          mapRef.current.removeLayer(geeLayer);
          setGeeLayer(null);
        }
        setCurrentGeometry(null);
      });
    }
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(mapRef.current);
    
    const samplesPane = mapRef.current.createPane("samplesPane");
    samplesPane.style.zIndex = 650;
    
    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, [projectId]); // Solo se vuelve a ejecutar cuando cambia projectId
  
  useEffect(() => {
    let drawOptions = {
      position: "topright",
      draw: {
        polygon: false,
        rectangle: false,
        circle: false,
        circlemarker: false,
        marker: false,
        polyline: false,
      },
    };

    if (isActiveOptionsMap.isActive && isActiveOptionsMap.module === "sampling") {
      if (isActiveOptionsMap.sampleType === "polygon") {
        drawOptions = {
          position: "topright",
          draw: {
            polygon: true,
            rectangle: { shapeOptions: { color: "#fff05f", weight: 2 } },
            circle: false,
            circlemarker: false,
            marker: false,
            polyline: false,
          },
          edit: { featureGroup: drawnItemsRef.current, remove: true },
        };
      } else if (isActiveOptionsMap.sampleType === "points") {
          const pointColor = window.currentSampleInfo?.color || "#ff7800";
          drawOptions = {
            position: "topright",
            draw: {
              polygon: false,
              rectangle: false,
              circle: false,
              marker: false, 
              polyline: false,
              circlemarker: { 
                shapeOptions: {
                  radius: 6,
                  color: "#000",
                  weight: 0.2,
                  opacity: 1,
                  fill: true,
                  fillColor: pointColor,
                  fillOpacity: 0.8,
                },
              },
            },
            edit: { featureGroup: drawnItemsRef.current, remove: true },
          };
      }
    } else if (
      isActiveOptionsMap.isActive &&
      isActiveOptionsMap.module === "satellite"
    ) {
      drawOptions = {
        position: "topright",
        draw: {
          polygon: false,
          rectangle: { shapeOptions: { color: "#0000ff", weight: 2 } },
          circle: false,
          circlemarker: false,
          marker: false,
          polyline: false,
        },
        edit: { featureGroup: drawnItemsRef.current, remove: true },
      };
    } else {
      if (drawControlRef.current && mapRef.current) {
        mapRef.current.removeControl(drawControlRef.current);
      }
    }
    drawControlRef.current = new L.Control.Draw(drawOptions);
    mapRef.current.addControl(drawControlRef.current);
    mapRef.current.on("draw:drawstart", (e) => {
      lastDrawType = e.layerType; // Guarda si es "rectangle", "polygon", etc.
    });
  }, [isActiveOptionsMap]);

  useEffect(() => {
    if (newLayer && mapRef.current) {
      mapRef.current.removeLayer(newLayer);
    }
    if (drawMap && mapRef.current) {
      if (geeLayer) {
        mapRef.current.removeLayer(geeLayer);
      }
      // Solo se limpian las capas si NO estamos en sampling
      if (isActiveOptionsMap.module !== "sampling") {
        drawnItemsRef.current.clearLayers();
      }
      const newLayerGEE = L.tileLayer(drawMap, {
        attribution: "Google Earth Engine",
        fullscreenControl: isActiveOptionsMap.module === "sampling" ? true : false,
        fullscreenControlOptions: {
          position: "topleft",
        },
        opacity: 0.7,
      });
      newLayerGEE.addTo(mapRef.current);
      const waitUntilSamplesLoaded = setInterval(() => {
        if (Array.isArray(mapGeojson?.data) && drawMap) {
          clearInterval(waitUntilSamplesLoaded);
          createImageBitmap(mapRef, drawMap);
        }
      }, 200);
      // setGeeLayer(newLayerGEE);
    }
  }, [drawMap]);

  /*useEffect(() => {
    if (!mapGeojson || !mapRef.current) return;

    if (newLayer && mapRef.current && !mapGeojson.add_layers) {
      mapRef.current.removeLayer(mapGeojson.data);
    }
    if (newLayer) {
      mapRef.current.removeLayer(newLayer);
    }
    if (mapGeojson && mapRef.current) {
      if (geoJsonLayer && !mapGeojson.add_layers) {
        mapRef.current.removeLayer(geoJsonLayer);
      }

      let color = mapGeojson.color || "#ff7800";
      let styleLayer = {
        style: { color: color, weight: 2 },
      };
      setNewLayer(L.geoJSON(mapGeojson.data, styleLayer).addTo(mapRef.current));
      setGeoJsonLayer(newLayer);
    }
  }, [mapGeojson]);*/

  useEffect(() => {
    if (!mapGeojson || !mapRef.current) return;
  
    // Quitar capas previas
    Object.values(geoJsonLayersRef.current).forEach((layer) => {
      if (mapRef.current.hasLayer(layer)) mapRef.current.removeLayer(layer);
    });
    geoJsonLayersRef.current = {};
    if (Array.isArray(mapGeojson.data)) {
      mapGeojson.data.forEach((sample) => {
        const fc = toFeatureCollectionSafe(sample.sampling_geojson);
        if (!fc.features.length) {
          console.warn("[DBG] sin features luego de saneo para clase:", sample?.class_name);
          return;
        }
    
        // Diagnóstico rápido
        const firstGeom = fc.features[0]?.geometry;
        if (firstGeom?.type === "Point" || firstGeom?.type === "MultiPoint") {
          const arr = firstGeom.type === "Point" ? [firstGeom.coordinates] : firstGeom.coordinates;
          console.log("[DBG] first coords:", (arr || []).slice(0, 5));
          const flat = (arr || []).flat().filter(Number.isFinite);
          const maxAbs = Math.max(...flat.map(v => Math.abs(v)), 0);
          if (maxAbs > 5000) console.warn("[ALERTA] UTM/metros detectado (reproyecta a EPSG:4326).");
        }
    
        const layer = L.geoJSON(fc, {
          pane: "samplesPane",
          filter: (f) => {
            const g = f.geometry;
            if (!g?.type) return false;
            if (g.type === "Point") {
              const c = g.coordinates;
              return Array.isArray(c) && c.length >= 2 && inRange(c[0], -180, 180) && inRange(c[1], -90, 90);
            }
            if (g.type === "MultiPoint") {
              return Array.isArray(g.coordinates) && g.coordinates.length > 0;
            }
            return true;
          },
          style: { color: sample.color || "#ff7800", weight: 2 },
          pointToLayer: (f, latlng) => {
            if (!latlng || !Number.isFinite(latlng.lat) || !Number.isFinite(latlng.lng)) {
              return L.layerGroup();
            }
            return L.circleMarker(latlng, {
              radius: 6,
              fillColor: f.properties?.color || sample.color || "#ff7800",
              color: "#000",
              weight: 1,
              opacity: 1,
              fillOpacity: 0.8,
            });
          },
        }).addTo(mapRef.current);
    
        geoJsonLayersRef.current[sample.class_name] = layer;
      });
    
      const layers = Object.values(geoJsonLayersRef.current);
      if (layers.length) {
        const group = L.featureGroup(layers);
        const bounds = group.getBounds();
        if (bounds.isValid()) {
          console.log("[DBG] bounds:", bounds.toBBoxString());
          mapRef.current.fitBounds(bounds.pad(0.2));
        }
      }
    }    

  }, [mapGeojson]);
  

  useEffect(() => {
    const handleGeometryDeleted = (e) => {
      const { class_name } = e.detail;
      const layer = geoJsonLayersRef.current[class_name];
      if (layer && mapRef.current?.hasLayer(layer)) {
        mapRef.current.removeLayer(layer);
      }
      delete geoJsonLayersRef.current[class_name];
  
      // Regenerar el control personalizado
      createImageBitmap(mapRef, drawMap);  
    };
  
    window.addEventListener("geometry-deleted", handleGeometryDeleted);
    return () => {
      window.removeEventListener("geometry-deleted", handleGeometryDeleted);
    };
  }, []);
  

  useEffect(() => {
    if (
      drawMap &&
      mapRef.current &&
      Array.isArray(mapGeojson?.data) &&
      mapGeojson.data.every((s) => s.sampling_geojson)
    ) {
      createImageBitmap(mapRef, drawMap);
    }
  }, [mapGeojson]);

  const createImageBitmap = (mapRef, drawMap) => {
    if (!mapRef.current) return;

    if (layerControl) {
      mapRef.current.removeControl(layerControl);
      setLayerControl(null);
    }
    if (customControlState) {
      mapRef.current.removeControl(customControlState);
      setCustomControl(null);
    }

    if (overlays) {
      Object.values(overlays).forEach((layer) => {
        if (mapRef.current.hasLayer(layer)) {
          mapRef.current.removeLayer(layer);
        }
      });
    }

      let drawMapObj = {};

      try {
        drawMapObj = JSON.parse(drawMap.replace(/'/g, '"'));
      } catch (error) {
        // drawMap no es un JSON, es una URL directa
        drawMapObj = { "Capa Satelital": drawMap };
      }
      
    const newOverlays = Object.entries(drawMapObj).reduce((acc, [key, value]) => {
      acc[key] = L.tileLayer(value);
      return acc;
    }, {});

    setOverlays(newOverlays);

    const newLayerControl = L.control.layers(null, newOverlays, {
      collapsed: false,
    });
    setLayerControl(newLayerControl);

    // VALIDACIÓN ANTES DE CREAR CONTROL PERSONALIZADO
    const hasOverlays = Object.keys(newOverlays).length > 0;
    const hasSamples = Object.keys(geoJsonLayersRef.current).length > 0;
    
    if (!hasOverlays && !hasSamples) {
      console.warn("No hay capas ni muestras activas para mostrar el control.");
      return;
    }

    // Eliminar control anterior desde el DOM si queda rastro
    const prevDom = document.querySelector(".leaflet-custom-control");
    if (prevDom) prevDom.remove();
    
    if (customControlState && mapRef.current) {
      mapRef.current.removeControl(customControlState);
      setCustomControl(null);
    }

    // También remover del mapa si hay una instancia previa
    if (customControlState && mapRef.current) {
      mapRef.current.removeControl(customControlState);
      setCustomControl(null);
    }
    if (!Object.keys(newOverlays).length) {
      console.warn("No hay capas satelitales disponibles");
      return;
    }
    const CustomControl = L.Control.extend({
      options: { position: "topright" },
      onAdd: function (map) {
        const container = L.DomUtil.create("div", "leaflet-custom-control");
        
        const contentWrapper = document.createElement("div");
        contentWrapper.className = "custom-control-content";
        container.appendChild(contentWrapper);
    
        // --- CAPAS ---
        const titleLayers = document.createElement("div");
        titleLayers.innerHTML = "<strong>Capas</strong>";
        contentWrapper.appendChild(titleLayers);
    
        const gridContainer = document.createElement("div");
        gridContainer.className = "grid-container";
    
        Object.entries(newOverlays).forEach(([name, layer]) => {
          const row = document.createElement("div");
          row.className = "grid-row";
    
          const checkbox = document.createElement("input");
          checkbox.type = "checkbox";
          checkbox.checked = map.hasLayer(layer);
          checkbox.className = "grid-checkbox";
          checkbox.onchange = () => {
            if (checkbox.checked) {
              map.addLayer(layer);
            } else {
              map.removeLayer(layer);
            }
          };
    
          const label = document.createElement("span");
          label.innerText = name.toUpperCase();
          label.className = "grid-label";
    
          const rangeInput = document.createElement("input");
          rangeInput.type = "range";
          rangeInput.min = 0;
          rangeInput.max = 1;
          rangeInput.step = 0.1;
          rangeInput.value = 1;
          rangeInput.oninput = (e) => layer.setOpacity(e.target.value);
          rangeInput.className = "grid-range";
    
          const removeButton = document.createElement("button");
          removeButton.innerHTML = "❌";
          removeButton.className = "grid-button";
          removeButton.onclick = () => {
            if (map.hasLayer(layer)) {
              map.removeLayer(layer);
            }
          };
    
          row.appendChild(checkbox);
          row.appendChild(label);
          row.appendChild(rangeInput);
          row.appendChild(removeButton);
          gridContainer.appendChild(row);
        });
    
        // --- MUESTRAS ---
        const titleSamples = document.createElement("div");
        titleSamples.innerHTML = "<strong>Muestras activas</strong>";
        titleSamples.style.marginTop = "8px";
        gridContainer.appendChild(titleSamples);

        if (Array.isArray(mapGeojson.data) && mapGeojson.data.length > 0) {
          mapGeojson.data.forEach((sample) => {
            if (!sample.sampling_geojson) return;
            const sampleLayer = geoJsonLayersRef.current[sample.class_name];
            const row = document.createElement("div");
            row.className = "grid-row";

            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.checked = sampleLayer && map.hasLayer(sampleLayer);
            checkbox.className = "grid-checkbox";
            checkbox.onchange = () => {
              if (checkbox.checked && sampleLayer) {
                map.addLayer(sampleLayer);
              } else if (sampleLayer) {
                map.removeLayer(sampleLayer);
              }
            };

            const label = document.createElement("span");
            label.innerText = sample.class_name;
            label.className = "grid-label";
            label.style.color = sample.color;

            const rangeInput = document.createElement("input");
            rangeInput.type = "range";
            rangeInput.min = 0;
            rangeInput.max = 1;
            rangeInput.step = 0.1;
            rangeInput.value = 1;
            rangeInput.oninput = (e) => {
              if (sampleLayer?.setStyle) {
                sampleLayer.setStyle({ opacity: e.target.value, fillOpacity: e.target.value });
              }
            };
            rangeInput.className = "grid-range";

            const colorBox = document.createElement("div");
            colorBox.style.width = "14px";
            colorBox.style.height = "14px";
            colorBox.style.borderRadius = "3px";
            colorBox.style.marginLeft = "4px";
            colorBox.style.backgroundColor = sample.color;
            colorBox.title = `Color de ${sample.class_name}`;            

            row.appendChild(checkbox);
            row.appendChild(label);
            row.appendChild(rangeInput);
            row.appendChild(colorBox);
            gridContainer.appendChild(row);
          });
        } else {
          const noSamplesMsg = document.createElement("div");
          noSamplesMsg.innerText = "No hay muestras activas.";
          noSamplesMsg.style.fontSize = "12px";
          noSamplesMsg.style.marginLeft = "10px";
          gridContainer.appendChild(noSamplesMsg);
        }

    
        contentWrapper.appendChild(gridContainer);

    
        return container;
      },
    });
    

    const customControl = new CustomControl();
    setCustomControl(customControl);
    mapRef.current.addControl(customControl);
    const zoomControl = document.querySelector(".leaflet-control-zoom");
      if (zoomControl && !document.querySelector("#layer-toggle-wrapper")) {
        const wrapper = document.createElement("div");
        wrapper.id = "layer-toggle-wrapper";
        //wrapper.className = "leaflet-bar";

        const btn = document.createElement("a");
        btn.href = "#";
        btn.title = "Mostrar/Ocultar capas";
        btn.className = "leaflet-control-layers-toggle";
        btn.style.fontSize = "18px";
        btn.style.lineHeight = "26px";
        btn.style.textAlign = "center";
        btn.style.padding = "0";
        btn.style.textDecoration = "none";
        btn.style.display = "block";

        btn.onclick = (e) => {
          e.preventDefault();
          const panel = document.querySelector(".leaflet-custom-control");
          if (panel) {
            panel.style.display = panel.style.display === "none" ? "block" : "none";
          }
        };

        wrapper.appendChild(btn);
        zoomControl.appendChild(wrapper);
      }

  };


  const handleDeletGEE = () => {
    if (mapRef.current) {
      if (geeLayer) {
        mapRef.current.removeLayer(geeLayer);
        setGeeLayer(null);
      }
      drawnItemsRef.current.clearLayers();
    }
  };

  return (
    <>
      <div className="map-wrapper">
        <Sidebar isOpen={true} />
        <div className="map-container">
          <div ref={mapContainerRef} className="map-area"></div>
        </div>
        {isLoading && (
          <>
            <div className="loading">
              <svg viewBox="0 0 800 800" xmlns="http://www.w3.org/2000/svg">
                <circle
                  className="spin2"
                  cx="400"
                  cy="400"
                  fill="none"
                  r="18"
                  strokeWidth="5"
                  stroke="#087e99"
                  strokeDasharray="700 1400"
                  strokeLinecap="round"
                />
              </svg>
            </div>
          </>
        )}
      </div>
    </>
  );
};

export default MapComponent;
