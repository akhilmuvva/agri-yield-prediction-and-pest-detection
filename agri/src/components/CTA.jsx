import React from "react";
import "../styles/cta.css";

export default function CTA({ onClick }) {
  return (
    <section className="cta-section">
      <div className="cta-inner container">
        <h2 className="cta-title">Ready to Transform Your Farming?</h2>
        <p className="cta-sub">Join thousands of farmers leveraging AI technology for smarter, more sustainable agriculture</p>

        <div className="cta-action">
          <button className="cta-btn" onClick={onClick}>
            Get Started Now
          </button>
        </div>
      </div>
    </section>
  );
}
