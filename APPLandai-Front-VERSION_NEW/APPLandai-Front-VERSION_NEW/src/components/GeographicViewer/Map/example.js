import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "leaflet-draw/dist/leaflet.draw.css";
import "leaflet-draw";

const MapComponent = () => {
  const mapRef = useRef(null);
  const drawnItemsRef = useRef(null);
  const drawControlRef = useRef(null);
  const [selectedShape, setSelectedShape] = useState("polygon");

  useEffect(() => {
    if (!mapRef.current) {
      // Inicializar el mapa
      mapRef.current = L.map("map").setView([51.505, -0.09], 13);

      // Agregar capa base de OpenStreetMap
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "© OpenStreetMap contributors",
      }).addTo(mapRef.current);

      // Crear capa de dibujos
      drawnItemsRef.current = new L.FeatureGroup();
      mapRef.current.addLayer(drawnItemsRef.current);
    }

    // Cargar los controles de dibujo al inicio
    updateDrawControl(selectedShape);
  }, []);

  // Función para actualizar los controles de dibujo
  const updateDrawControl = (shape) => {
    if (!mapRef.current) return;

    // Eliminar control de dibujo anterior si existe
    if (drawControlRef.current) {
      mapRef.current.removeControl(drawControlRef.current);
    }

    // Configurar opciones del control de dibujo
    const drawOptions = {
      position: "topright",
      draw: {
        polygon: shape === "polygon" ? {} : false,
        rectangle: shape === "rectangle" ? {} : false,
        circle: shape === "circle" ? {} : false,
        marker: shape === "marker" ? {} : false,
        polyline: shape === "polyline" ? {} : false,
      },
      edit: {
        featureGroup: drawnItemsRef.current, // Permite editar dibujos previos
        remove: true,
      },
    };

    // Crear nuevo control de dibujo
    drawControlRef.current = new L.Control.Draw(drawOptions);
    mapRef.current.addControl(drawControlRef.current);

    // Agregar evento para guardar los dibujos en la capa de `drawnItemsRef`
    mapRef.current.on(L.Draw.Event.CREATED, (e) => {
      const { layer } = e;
      drawnItemsRef.current.addLayer(layer);
    });
  };

  return (
    <div>
      <select
        onChange={(e) => {
          setSelectedShape(e.target.value);
          updateDrawControl(e.target.value);
        }}
        value={selectedShape}
      >
        <option value="polygon">Polígono</option>
        <option value="rectangle">Rectángulo</option>
        <option value="circle">Círculo</option>
        <option value="marker">Marcador</option>
        <option value="polyline">Línea</option>
      </select>

      <div id="map" style={{ height: "500px" }}></div>
    </div>
  );
};

export default MapComponent;