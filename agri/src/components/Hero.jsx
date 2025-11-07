import React from "react";
import { useNavigate } from "react-router-dom";

function IconTrend() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M3 17l6-6 4 4 8-8" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  );
}
function IconBug() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M9 17v2M15 17v2M7 9h10" stroke="#fff" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M12 3v4" stroke="#fff" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
      <circle cx="12" cy="12" r="3" stroke="#fff" strokeWidth="1.6" />
    </svg>
  );
}

export default function Hero() {
  const navigate = useNavigate();

  return (
    <section className="hero">
      <div className="hero-overlay" />

      <div className="container hero-content">
        <div className="hero-badge">
          <svg width="14" height="14" viewBox="0 0 24 24" aria-hidden fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M12 2C8 6 4 9 4 13c0 5 4 7 8 9 4-2 8-4 8-9 0-4-4-7-8-11z" fill="#DFF6E7"/>
            <path d="M7 12a5 5 0 019.9-1" stroke="#2F8F3B" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          <span>Powered by AI & Machine Learning</span>
        </div>

        <h1 className="hero-title">
          Smart Agriculture for <br/>
          Better Yields
        </h1>

        <p className="hero-sub">
          Harness the power of artificial intelligence to predict crop yields and detect pest infestations. Make data-driven decisions for sustainable farming.
        </p>

        <div className="hero-ctas">
          <button className="btn btn-primary" onClick={() => navigate('/yield')}>
            <span className="btn-icon"><IconTrend /></span>
            <span>Predict Yield</span>
          </button>

          <button className="btn btn-secondary" onClick={() => navigate('/pest')}>
            <span className="btn-icon"><IconBug/></span>
            <span>Detect Pests</span>
          </button>
        </div>
      </div>
    </section>
  );
}
