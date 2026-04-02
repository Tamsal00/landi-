import React, { useState } from "react";
import { BrowserRouter as Router, Route, Routes } from "react-router-dom";
import Navbar from "../components/Navbar/Navbar";
import Login from "../components/Auth/Login/Login";
import Homepage from "../components/Homepage/Homepage";
import RequestPasswordReset from "../components/Auth/Resetpass/Resetpass";
import ResetPassword from "../components/Auth/Newpass/Newpass";
import NewProject from "../components/Newproject/Newproject";
import EditProject from "../components/Editproject/Editproject";
import MapComponent from "../components/GeographicViewer/Map/Map";
import ProtectedRoute from "../components/Tokens/ProtectedRoute";
import AnalysisPage from "../components/GeographicViewer/AnalysisModule/AnalysisPage"; 

const App = () => {
  const [language, setLanguage] = useState("Español");

  const handleLanguageChange = (newLanguage) => {
    setLanguage(newLanguage);
    console.log(`Idioma cambiado a: ${newLanguage}`);
  };

  return (
    <Router>
      <Navbar language={language} handleLanguageChange={handleLanguageChange} />
      <Routes>
        {/* Ruta de Login (pública) */}
        <Route path="/" element={<Login language={language} />} />

        {/* Rutas protegidas */}
        <Route
          path="/homepage"
          element={
            <ProtectedRoute>
              <Homepage language={language} />
            </ProtectedRoute>
          }
        />
        <Route
          path="/new-project"
          element={
            <ProtectedRoute>
              <NewProject language={language} />
            </ProtectedRoute>
          }
        />
        <Route
          path="/projects/edit/:id"
          element={
            <ProtectedRoute>
              <EditProject language={language} />
            </ProtectedRoute>
          }
        />
        <Route
          path="/projects/map/:projectId"
          element={
            <ProtectedRoute>
              <MapComponent />
            </ProtectedRoute>
          }
        />
        <Route
          path="/project/:projectId/analysis"
          element={
            <ProtectedRoute>
              <AnalysisPage />
            </ProtectedRoute>
          }
        />

        {/* Rutas públicas adicionales */}
        <Route
          path="/password-reset"
          element={<RequestPasswordReset language={language} />}
        />
        <Route
          path="/password-reset-confirm/:uidb64/:token"
          element={<ResetPassword language={language} />}
        />
      </Routes>
    </Router>
  );
};

export default App;
