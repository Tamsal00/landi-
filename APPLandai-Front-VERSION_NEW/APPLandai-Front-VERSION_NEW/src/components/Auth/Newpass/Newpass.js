import React, { useState } from "react";
import { useParams } from "react-router-dom";
import apiClient from "../../Tokens/apiClient"; // Usa apiClient.js
import "bootstrap/dist/css/bootstrap.min.css";
import "./Newpass.css"; 
import Login from "../Login/Login";

const ResetPassword = ({ language }) => {
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);
  const { uidb64, token } = useParams();
  const [showLogin, setShowLogin] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (password !== confirmPassword) {
      setError(
        language === "English"
          ? "Passwords do not match."
          : "Las contraseñas no coinciden."
      );
      return;
    }

    try {
      console.log(`Submitting request to: /password-reset-confirm/${uidb64}/${token}/`);

      const response = await apiClient.post(`/password-reset-confirm/${uidb64}/${token}/`, {
        password
      });

      if (response.status === 200) {
        setMessage(
          language === "English"
            ? "Password has been reset successfully."
            : "La contraseña ha sido restablecida con éxito."
        );
        setTimeout(() => setShowLogin(true), 3000);
      }
    } catch (error) {
      console.error("Error during password reset:", error);

      let errorMessage = language === "English"
        ? "Failed to reset password."
        : "Error al restablecer la contraseña.";

      if (error.response?.data?.error) {
        errorMessage = error.response.data.error;
      }

      setError(errorMessage);
    }
  };

  if (showLogin) {
    return <Login language={language} />;
  }

  return (
    <div className="app">
      <div className="newpass-box">
        <h2>
          {language === "English"
            ? "Reset password"
            : "Restablecer contraseña"}
        </h2>
        {message && <p className="text-success">{message}</p>}
        {error && <p className="text-danger">{error}</p>}
        <form onSubmit={handleSubmit}>
          <div className="mb-3">
            <label htmlFor="password" className="form-label">
              {language === "English" ? "New password :" : "Nueva contraseña :"}
            </label>
            <input
              type="password"
              className="form-control"
              id="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={
                language === "English"
                  ? "Enter your new password"
                  : "Ingresa tu nueva contraseña"
              }
              required
            />
          </div>
          <div className="mb-3">
            <label htmlFor="confirmPassword" className="form-label">
              {language === "English"
                ? "Confirm password :"
                : "Confirmar contraseña :"}
            </label>
            <input
              type="password"
              className="form-control"
              id="confirmPassword"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder={
                language === "English"
                  ? "Confirm your new password"
                  : "Confirma tu nueva contraseña"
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
              {language === "English"
                ? "RESET"
                : "RESTABLECER"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default ResetPassword;
