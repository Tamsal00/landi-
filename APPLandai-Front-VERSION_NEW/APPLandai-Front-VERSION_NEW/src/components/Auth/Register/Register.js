import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import apiClient from "../../Tokens/apiClient";
import "bootstrap/dist/css/bootstrap.min.css";
import "./Register.css";
import Login from "../Login/Login";

function safeNavigate(navigate, to, options = {}) {
  try {
    navigate(to, options);
  } catch {
    // Fallback si por cualquier motivo navigate no funciona (contexto fuera del Router, iframe, etc.)
    if (typeof to === "string") {
      window.location.assign(to);
    } else if (to?.pathname) {
      window.location.assign(to.pathname);
    } else {
      window.location.assign("/");
    }
  }
}

const Register = ({ language }) => {
  const [showLogin, setShowLogin] = useState(false);
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    first_name: "",
    last_name: "",
    email: "",
    username: "",
    password: "",
    phone: "",
    country: "",
    entity: "",
  });

  const [countries, setCountries] = useState([]);
  const [error, setError] = useState(null);
  const [fieldErrors, setFieldErrors] = useState({});

  // Cargar países desde la API
  useEffect(() => {
    const fetchCountries = async () => {
      try {
        const response = await apiClient.get("/countries/");
        setCountries(response.data);
      } catch (error) {
        console.error("Error fetching countries:", error);
      }
    };
    fetchCountries();
  }, []);

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    setFieldErrors((prev) => ({ ...prev, [name]: "" }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);

    try {
      const response = await apiClient.post("/register/", formData);

      if (response.status === 201) {
        // Redirigir SIEMPRE a la raíz (/) tras registrarse
        safeNavigate(navigate, "/", {
          replace: true,
          state: {
            registered: true,
            email: formData.email,
          },
        });
        return;
      }

      // Si no fue 201, muestra error genérico
      setError(language === "English" ? "Registration failed." : "El registro falló.");
    } catch (error) {
      console.error("Error en el registro:", error);

      const newErrors = {};
      if (error.response?.data?.username) {
        newErrors.username =
          language === "English"
            ? "This username is already taken. Try another."
            : "Este usuario ya está registrado. Prueba otro.";
      }
      if (error.response?.data?.email) {
        newErrors.email =
          language === "English"
            ? "This email is already in use. Try another."
            : "Este correo ya está en uso. Intenta con otro.";
      }

      setFieldErrors(newErrors);
      if (!newErrors.username && !newErrors.email) {
        setError(language === "English" ? "Registration failed." : "El registro falló.");
      }
    }
  };

  if (showLogin) {
    return <Login language={language} />;
  }

  return (
    <>
      <div className="app d-flex justify-content-center align-items-center ">
        <div className="register-box">
          <h2>{language === "English" ? "Register for LandAI" : "Regístrate en LandAI"}</h2>
          {error && <p className="text-danger">{error}</p>}
          <form onSubmit={handleSubmit}>
            <div className="row">
              {/* Nombre */}
              <div className="col-md-6 mb-3">
                <label htmlFor="first_name" className="form-label">
                  {language === "English" ? "First name" : "Nombre"}
                </label>
                <input
                  type="text"
                  className="form-control"
                  id="first_name"
                  name="first_name"
                  value={formData.first_name}
                  onChange={handleInputChange}
                  placeholder={language === "English" ? "Enter your first name" : "Ingresa tu nombre"}
                  required
                />
              </div>

              {/* País */}
              <div className="col-md-6 mb-3">
                <label htmlFor="country" className="form-label">
                  {language === "English" ? "Country" : "País"}
                </label>
                <select
                  className="form-select"
                  id="country"
                  name="country"
                  value={formData.country}
                  onChange={handleInputChange}
                  required
                >
                  <option value="">{language === "English" ? "Select a country" : "Selecciona un país"}</option>
                  {countries.map((country) => (
                    <option key={country.id} value={country.id}>
                      {country.name}
                    </option>
                  ))}
                </select>
              </div>

              {/* Apellido */}
              <div className="col-md-6 mb-3">
                <label htmlFor="last_name" className="form-label">
                  {language === "English" ? "Last name" : "Apellido"}
                </label>
                <input
                  type="text"
                  className="form-control"
                  id="last_name"
                  name="last_name"
                  value={formData.last_name}
                  onChange={handleInputChange}
                  placeholder={language === "English" ? "Enter your last name" : "Ingresa tu apellido"}
                  required
                />
              </div>

              {/* Usuario */}
              <div className="col-md-6 mb-3">
                <label htmlFor="username" className="form-label">
                  {language === "English" ? "Username" : "Usuario"}
                </label>
                <input
                  type="text"
                  className={`form-control ${fieldErrors.username ? "is-invalid" : ""}`}
                  id="username"
                  name="username"
                  value={formData.username}
                  onChange={handleInputChange}
                  placeholder={language === "English" ? "Choose a username" : "Elige un usuario"}
                  required
                />
                {fieldErrors.username && <div className="invalid-feedback">{fieldErrors.username}</div>}
              </div>

              {/* Email */}
              <div className="col-md-6 mb-3">
                <label htmlFor="email" className="form-label">
                  {language === "English" ? "Email" : "Correo electrónico"}
                </label>
                <input
                  type="email"
                  className={`form-control ${fieldErrors.email ? "is-invalid" : ""}`}
                  id="email"
                  name="email"
                  value={formData.email}
                  onChange={handleInputChange}
                  placeholder={language === "English" ? "Enter your email" : "Ingresa tu correo"}
                  required
                />
                {fieldErrors.email && <div className="invalid-feedback">{fieldErrors.email}</div>}
              </div>

              {/* Entidad */}
              <div className="col-md-6 mb-3">
                <label htmlFor="entity" className="form-label">
                  {language === "English" ? "Entity" : "Entidad"}
                </label>
                <input
                  type="text"
                  className="form-control"
                  id="entity"
                  name="entity"
                  value={formData.entity}
                  onChange={handleInputChange}
                  placeholder={language === "English" ? "Enter your entity" : "Ingresa tu entidad"}
                  required
                />
              </div>

              {/* Contraseña */}
              <div className="col-md-6 mb-3">
                <label htmlFor="password" className="form-label">
                  {language === "English" ? "Password" : "Contraseña"}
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

              {/* Teléfono */}
              <div className="col-md-6 mb-3">
                <label htmlFor="phone" className="form-label">
                  {language === "English" ? "Phone" : "Teléfono"}
                </label>
                <input
                  type="tel"
                  className="form-control"
                  id="phone"
                  name="phone"
                  value={formData.phone}
                  onChange={handleInputChange}
                  placeholder={language === "English" ? "Enter your phone number" : "Ingresa tu teléfono"}
                  required
                />
              </div>
            </div>

            {/* Botones */}
            <div className="d-flex justify-content-between">
              <button type="button" className="btn btn-primary" onClick={() => setShowLogin(true)}>
                {language === "English" ? "CANCEL" : "CANCELAR"}
              </button>
              <button type="submit" className="btn btn-primary">
                {language === "English" ? "REGISTER" : "REGISTRAR"}
              </button>
            </div>
          </form>
        </div>
        <div className="custom-shape-divider-bottom-1739745896">
          <svg data-name="Layer 1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 120" preserveAspectRatio="none">
            <path
              d="M985.66,92.83C906.67,72,823.78,31,743.84,14.19c-82.26-17.34-168.06-16.33-250.45.39-57.84,11.73-114,31.07-172,41.86A600.21,600.21,0,0,1,0,27.35V120H1200V95.8C1132.19,118.92,1055.71,111.31,985.66,92.83Z"
              className="shape-fill"
            ></path>
          </svg>
        </div>
      </div>
    </>
  );
};

export default Register;
