// ProtectedRoute.jsx
import React from "react";
import { Navigate } from "react-router-dom";

const ProtectedRoute = ({ children }) => {
  const userData = localStorage.getItem("user");
  // Si no hay datos del usuario, redirige a la página de login (ruta "/")
  if (!userData) {
    return <Navigate to="/" replace />;
  }
  return children;
};

export default ProtectedRoute;
