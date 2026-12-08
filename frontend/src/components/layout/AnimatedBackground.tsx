import React from 'react';
import { motion, useScroll, useTransform } from 'framer-motion';
import { Scene3DBackground } from './Scene3DBackground';

interface AnimatedBackgroundProps {
  isDemo?: boolean;
  backdropMode?: 'field' | 'radar';
}

export const AnimatedBackground: React.FC<AnimatedBackgroundProps> = ({
  isDemo = false,
  backdropMode = 'field',
}) => {
  const { scrollYProgress } = useScroll();
  const photoScale = useTransform(scrollYProgress, [0, 1], [1.04, 1.14]);
  const photoY = useTransform(scrollYProgress, [0, 1], ['0%', '-6%']);
  const glowY = useTransform(scrollYProgress, [0, 1], ['0%', '20%']);

  return (
    <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#04120D]">
      {/* Layer 1: Golden-Hour Seedling Macro Photograph with Scroll Parallax */}
      {backdropMode === 'field' && (
        <motion.div
          style={{ scale: photoScale, y: photoY }}
          className="absolute inset-0 h-full w-full will-change-transform"
        >
          <img
            src="/images/hero-seedling.jpg"
            alt=""
            aria-hidden="true"
            className="h-full w-full object-cover object-center opacity-90 saturate-[1.18]"
          />
        </motion.div>
      )}

      {/* Layer 2: Light Botanical Vignette so lush green leaves & sunlight stay vivid */}
      <div
        className={`absolute inset-0 transition-colors duration-700 ${
          backdropMode === 'field'
            ? 'bg-gradient-to-b from-[#04120D]/45 via-[#04120D]/20 to-[#04120D]/65'
            : 'bg-[#04120D]/92'
        }`}
      />

      {/* Warm golden-hour sun bloom / mode radial glow */}
      <motion.div
        style={{ y: glowY }}
        className={`absolute -top-36 left-1/2 h-[600px] w-[920px] -translate-x-1/2 rounded-full blur-[140px] transition-colors duration-700 ${
          isDemo
            ? 'bg-amber-500/15'
            : backdropMode === 'field'
            ? 'bg-emerald-400/14'
            : 'bg-emerald-500/12'
        }`}
      />

      {/* Layer 3: Real-time Three.js 3D Topographic Wireframe & Floating Spores */}
      <Scene3DBackground isDemo={isDemo} />
    </div>
  );
};
