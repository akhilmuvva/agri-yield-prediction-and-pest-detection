import React from "react";
import { useNavigate } from "react-router-dom";
import "../styles/features.css";

function IconYield() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden>
      <path d="M3 3v18h18" stroke="#2F8F3B" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M7 14l3-4 4 5 5-8" stroke="#2F8F3B" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  );
}

function IconPest() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden>
      <path d="M12 2v4" stroke="#2F8F3B" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M4 10c1-3 4-5 8-5s7 2 8 5" stroke="#2F8F3B" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M6 18c1-2 3-3 6-3s5 1 6 3" stroke="#2F8F3B" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"/>
      <circle cx="12" cy="12" r="2" stroke="#2F8F3B" strokeWidth="1.4"/>
    </svg>
  );
}

function FeatureCard({ img, imgAlt, imgPosition, title, icon, description, bullets, ctaText, to }) {
  const navigate = useNavigate();

  return (
    <article className="feature-card">
      <div className="feature-media">
        <img src={img} alt={imgAlt || title} style={{ objectPosition: imgPosition || 'center' }} />
      </div>

      <div className="feature-body">
        <h3 className="feature-title">
          <span className="feature-icon" aria-hidden>{icon}</span>
          {title}
        </h3>

        <p className="feature-desc">{description}</p>

        <ul className="feature-bullets">
          {bullets.map((b, i) => (
            <li key={i}>{b}</li>
          ))}
        </ul>

        <div className="feature-cta">
          <button className="btn btn-full" onClick={() => to ? navigate(to) : null}>{ctaText}</button>
        </div>
      </div>
    </article>
  );
}

export default function Features() {
  const yieldBullets = [
    "State-specific agricultural context and crop data",
    "Analyze soil types, rainfall, and fertilizer usage",
    "Get predicted yield percentages with confidence scores",
  ];

  const pestBullets = [
    "Upload crop or leaf images for instant analysis",
    "Identify pest types and severity levels",
    "Receive treatment recommendations and action plans",
  ];

  return (
    <section className="features-section">
      <div className="container features-inner">
        <header className="features-header">
          <h2>Comprehensive Agricultural Intelligence</h2>
          <p>
            Our platform provides state-specific insights and AI-powered analysis to optimize your farming operations
          </p>
        </header>

        <div className="features-grid">
          <FeatureCard
            img="https://img.freepik.com/premium-photo/aiassisted-crop-monitoring-yield-prediction_861346-39794.jpg"
            imgAlt="AI-assisted crop monitoring and yield prediction"
            imgPosition="center top"
            title="Yield Prediction"
            icon={<IconYield />}
            description="Accurate crop yield forecasting based on regional data"
            bullets={yieldBullets}
            ctaText="Start Prediction"
            to="/yield"
          />

          <FeatureCard
            img="https://miro.medium.com/v2/resize:fit:1200/1*BND0zVNGrZrKL3EHA9gdYA.png"
            imgAlt="Pest detection and leaf analysis"
            imgPosition="center center"
            title="Pest Detection"
            icon={<IconPest />}
            description="AI-powered pest identification from crop images"
            bullets={pestBullets}
            ctaText="Detect Pests"
            to="/pest"
          />
        </div>
      </div>
    </section>
  );
}
