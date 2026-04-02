import React, { useState } from "react";
import apiClient from "../../Tokens/apiClient"; // Usa apiClient.js
import "bootstrap/dist/css/bootstrap.min.css";
import "./Resetpass.css"; 
import Login from "../Login/Login";

const RequestPasswordReset = ({ language }) => {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);
  const [showLogin, setShowLogin] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const response = await apiClient.post("/password-reset/", { email });

      if (response.status === 200) {
        setMessage(
          language === "English"
            ? "A reset link has been sent to your email."
            : "Se ha enviado un enlace de restablecimiento al correo."
        );
        setError(null);
      }
    } catch (error) {
      console.error("Error during password reset request:", error);

      let errorMessage = language === "English"
        ? "Failed to send reset link."
        : "Error al enviar el enlace de restablecimiento.";

      if (error.response?.data?.error) {
        errorMessage = error.response.data.error;
      }

      setError(errorMessage);
      setMessage(null);
    }
  };

  if (showLogin) {
    return <Login language={language} />;
  }

  return (
    <div className="app d-flex justify-content-center align-items-center ">
      <div className="resetpass-box">
        <h2>
          {language === "English"
            ? "Reset password"
            : "Restablecer contraseña"}
        </h2>
        {message && <p className="text-success">{message}</p>}
        {error && <p className="text-danger">{error}</p>}
        <form onSubmit={handleSubmit}>
          <div className="mb-3">
            <label htmlFor="email" className="form-label">
              {language === "English" ? "Email :" : "Correo :"}
            </label>
            <input
              type="email"
              className="form-control"
              id="email"
              name="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder={
                language === "English"
                  ? "Enter your email"
                  : "Ingresa tu correo"
              }
              required
            />
          </div>
          <div className="d-flex justify-content-between">
            <button 
              type="button" 
              className="btn btn-primary"
              onClick={() => setShowLogin(true)} // Redirige a la pantalla de inicio de sesión
            >
              {language === "English" ? "CANCEL" : "CANCELAR"}
            </button>
            <button type="submit" className="btn btn-primary">
              {language === "English" ? "SUBMIT" : "ENVIAR"}
            </button>
          </div>
        </form>
      </div>
      <div className="custom-shape-divider-bottom-1739745896">
        <svg data-name="Layer 1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 120" preserveAspectRatio="none">
          <path d="M985.66,92.83C906.67,72,823.78,31,743.84,14.19c-82.26-17.34-168.06-16.33-250.45.39-57.84,11.73-114,31.07-172,41.86A600.21,600.21,0,0,1,0,27.35V120H1200V95.8C1132.19,118.92,1055.71,111.31,985.66,92.83Z" class="shape-fill"></path>
        </svg>
      </div>
    </div>
  );
};

export default RequestPasswordReset;
