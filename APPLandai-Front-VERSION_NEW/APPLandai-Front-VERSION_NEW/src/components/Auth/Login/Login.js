import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import apiClient from "../../Tokens/apiClient"; // Usa apiClient
import { saveTokens, getAccessToken } from "../../Tokens/auth"; // Manejo de tokens
import "bootstrap/dist/css/bootstrap.min.css";
import "./Login.css";
import Register from "../Register/Register";
import imgPath from '../../../assets/logos/VARIACION-3-LOGO-LAND-AI.png'

import { GoogleLogin } from '@react-oauth/google'

const Login = ({ language }) => {
  const [showRegister, setShowRegister] = useState(false);
  const [formData, setFormData] = useState({ email: "", password: "" });
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    if (getAccessToken()) {
      navigate("/homepage");
    }
  }, [navigate]);

  if (showRegister) {
    return <Register language={language} />;
  }

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData({ ...formData, [name]: value });
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    try {
      const response = await apiClient.post("/token/", formData);

      if (response.status === 200) {
        console.log("Login successful:", response.data);

        saveTokens(response.data.access, response.data.refresh, response.data.user);

        navigate("/homepage");
      }
    } catch (error) {
      console.error("Error:", error);
      setError(
        error.response?.data?.detail ||
        (language === "English" ? "Invalid credentials" : "Credenciales inválidas")
      );
    }
  };

  const handleGoogleLogin = () => {
    window.location.href = `${process.env.REACT_APP_API_URL}/accounts/google/login/`;
  };
  const onSuccess = async (res) => {
    console.log('Login success! Current User: ', res.profileObj)
  }

  const onFailure = async (res) => {
    console.log('Login Failed! res: ', res)
  }

  const CLIENT_ID = process.env['REACT_APP_GOOGLE_CLIENT_ID']

  return (
    <div className="app">
      <div className="login-box">
        <div className="img-logo-content">
          <img className="img-logo" src={imgPath} width="2rem" height="2rem"/>
        </div>
        <form onSubmit={handleLogin}>
          <div className="mb-3">
            <label htmlFor="email" className="form-label">
              {language === "English" ? "Email :" : "Correo :"}
            </label>
            <input
              type="email"
              className="form-control"
              id="email"
              name="email"
              value={formData.email}
              onChange={handleInputChange}
              placeholder={language === "English" ? "Enter your email" : "Ingresa tu correo"}
              required
            />
          </div>
          <div className="mb-3">
            <label htmlFor="password" className="form-label">
              {language === "English" ? "Password :" : "Contraseña :"}
            </label>
            <input
              type="password"
              className="form-control"
              id="password"
              name="password"
              value={formData.password}
              onChange={handleInputChange}
              placeholder={language === "English" ? "Enter your password" : "Ingresa tu contraseña"}
              required
            />
          </div>
          <p className="text-left mt-3">
            <a href="/password-reset" className="text-primary text-decoration-none">
              {language === "English" ? "Forgot your password?" : "¿Olvidaste tu contraseña?"}
            </a>
          </p>
          {error && <p className="text-danger">{error}</p>}

          <button type="submit" className="btn btn-primary w-100">
            {language === "English" ? "LOGIN" : "INICIAR SESIÓN"}
          </button>
        </form>
        <p className="text-center mt-3">
          {language === "English" ? "Don't have an account?" : "¿No tienes una cuenta?"}{" "}
          <button className="btn btn-link text-primary" onClick={() => setShowRegister(true)}>
            {language === "English" ? "Register" : "Regístrate"}
          </button>
        </p>
        <div className="singButton">
          <GoogleLogin
            onSuccess={(credentialResponse) => {
              console.log(credentialResponse);
            }}
            onError={() => {
              console.log('Login Failed');
            }}
          />

        </div>
        {/*<button className="btn btn-google w-100" onClick={handleGoogleLogin}>
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" height="20" width="20">
            <path fill="#4285f4" d="M386 400c45-42 65-112 53-179H260v74h102c-4 24-18 44-38 57z"></path>
            <path fill="#34a853" d="M90 341a192 192 0 0 0 296 59l-62-48c-53 35-141 22-171-60z"></path>
            <path fill="#fbbc02" d="M153 292c-8-25-8-48 0-73l-63-49c-23 46-30 111 0 171z"></path>
            <path fill="#ea4335" d="M153 219c22-69 116-109 179-50l55-54c-78-75-230-72-297 55z"></path>
          </svg>
          {language === "English" ? "Sign in with Google" : "Iniciar sesión con Google"}
        </button>*/}
      </div>
      <div className="custom-shape-divider-bottom-1739745896">
        <svg data-name="Layer 1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 120" preserveAspectRatio="none">
          <path d="M985.66,92.83C906.67,72,823.78,31,743.84,14.19c-82.26-17.34-168.06-16.33-250.45.39-57.84,11.73-114,31.07-172,41.86A600.21,600.21,0,0,1,0,27.35V120H1200V95.8C1132.19,118.92,1055.71,111.31,985.66,92.83Z" className="shape-fill"></path>
        </svg>
      </div>
    </div>
  );
};

export default Login;
