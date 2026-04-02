import React from "react";
import { useNavigate } from "react-router-dom";
import { removeTokens } from "../Tokens/auth";

const Logout = () => {
  const navigate = useNavigate();

  const handleLogout = () => {
    removeTokens();
    navigate("/");
  };

  return <button onClick={handleLogout}>Cerrar sesión</button>;
};

export default Logout;
