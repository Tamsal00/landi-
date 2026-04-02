import React from "react";
import { useCallback } from "react";
import Particles from "react-tsparticles";
import { loadFull } from "tsparticles";



const ParticlesBackground = () => {
  const particlesInit = useCallback( (engine) => {
    loadFull(engine); // Carga el motor completo
  }, []);

  return (
    <div>
      <Particles
        init={particlesInit}
        
      />
    </div>
  );
};

export default ParticlesBackground;
