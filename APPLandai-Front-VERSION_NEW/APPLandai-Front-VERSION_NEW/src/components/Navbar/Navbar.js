import React, { useState, useEffect } from "react";
import { FaBell, FaCog, FaSignOutAlt, } from "react-icons/fa";
import "./Navbar.css";
import { ReactComponent as LogoSVG } from '../../assets/logos/Logo_v3.svg';
import { Navigate, useNavigate } from "react-router-dom";
import { Link } from "react-router-dom";


const Navbar = ({ language, handleLanguageChange }) => {
  const [showDropdown, setShowDropdown] = useState(false);
  const navigate = useNavigate();
  const userData = (() => {
    try {
      const raw = localStorage.getItem("user");
      if (!raw) return null;
      const t = raw.trim();
      if (t[0] !== '{' && t[0] !== '[') return null; // no parece JSON
      return JSON.parse(raw);
    } catch {
      localStorage.removeItem("user");
      return null;
    }
  })();

  const toggleDropdown = () => {
    setShowDropdown((prevState) => !prevState);
  };

  const handleClickOutside = (event) => {
    if (!event.target.closest(".settings-container")) {
      setShowDropdown(false);
    }
  };

  useEffect(() => {
    document.addEventListener("click", handleClickOutside);
    return () => {
      document.removeEventListener("click", handleClickOutside);
    };
  }, []);

  const handleLogout = () => {
    localStorage.clear();
    navigate("/");
  };

  return (
    <nav className="navbar navbar-expand-lg">
      <div className="container">
      <Link className="navbar-brand" to="/">
        <LogoSVG className="Icon-svg" fill="#fff" />
      </Link>
        { userData && (
          <div className="settings-container">
            <button
              className="btn-icon"
              aria-label="notification"
            >
              <FaBell />
            </button>
            <button
              className="btn-icon"
              aria-label="Settings"
            >
              <FaCog />
            </button>
            <button
              className="btn-icon"
              aria-label="Settings"
              onClick={toggleDropdown}
              aria-expanded={showDropdown}
            >
              <div className="avatar">
                <img src="https://img.freepik.com/psd-gratis/3d-ilustracion-persona-gafas-sol_23-2149436188.jpg" alt="" />
              </div>
            </button>

            {showDropdown && (
              <div className="settings-dropdown">
                <div className="menu-section">
                  <p className="menu-header">Usuario</p>
                  <hr />
                  <section className="main">
                    <div className="nav-item">
                      <span className="nav-text">Dashboard</span>
                    </div>
                    <div className="nav-item">
                      <span className="nav-text">Audience</span>
                    </div>
                    <div className="nav-item">
                      <span className="nav-text">Posts</span>
                    </div>
                    <div className="nav-item current">
                      <span className="nav-text">Schedules</span>
                    </div>
                  </section>
                  <hr />
                  <button className="btn-icon sub-icon" onClick={handleLogout}>
                    <FaSignOutAlt /> <span className="mx-1">Logout</span>
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </nav>
  );
};

export default Navbar;
