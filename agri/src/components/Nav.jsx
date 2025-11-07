import React from "react";
import { NavLink } from "react-router-dom";

export default function Nav() {
  return (
    <header className="site-header">
      <div className="container nav-inner">
        <div className="logo">
          <svg className="logo-icon" viewBox="0 0 24 24" width="28" height="28" aria-hidden>
            <path fill="#2F8F3B" d="M3 12c0 4.97 4.03 9 9 9 0 0 3-5-2-9s-7-7-7-7-1 2-0 7z"/>
            <path fill="#2F8F3B" d="M21 3c-2 2-6 5-12 6 0 0 4 0 8-2 4-2 6-4 4-4z"/>
          </svg>
          <span className="brand">AgriTech AI</span>
        </div>

        <nav className="top-nav" aria-label="Main navigation">
          <NavLink to="/" end className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}>
            Home
          </NavLink>
          <NavLink to="/yield" className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}>
            Yield Prediction
          </NavLink>
          <NavLink to="/pest" className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}>
            Pest Detection
          </NavLink>
          <NavLink to="/model-admin" className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}>
            Model Admin
          </NavLink>
        </nav>
      </div>
    </header>
  );
}
