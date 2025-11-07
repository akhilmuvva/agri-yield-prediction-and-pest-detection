import React from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import Nav from "./components/Nav";
import Hero from "./components/Hero";
import Features from "./components/Features";
import YieldPrediction from "./components/YieldPrediction";
import PestDetection from "./components/PestDetection";
import ModelAdmin from "./components/ModelAdmin";
import CTA from "./components/CTA";

export default function App() {
  return (
    <div>
      <Nav />
      <main>
        <Routes>
          <Route
            path="/"
            element={
              <>
                <Hero />
                <Features />
                <CTA />
              </>
            }
          />

          <Route path="/yield" element={<YieldPrediction />} />
          <Route path="/pest" element={<PestDetection />} />
          <Route path="/model-admin" element={<ModelAdmin />} />

          {/* fallback to home */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
