"use client";

import createGlobe from "cobe";
import { useEffect, useRef } from "react";
import type { Marker } from "@/lib/geo";

// Cores do tema em RGB 0–1 (tinta #121212, azul #1d3fd6, papel #f4f1ea).
const INK: [number, number, number] = [18 / 255, 18 / 255, 18 / 255];
const BLUE: [number, number, number] = [29 / 255, 63 / 255, 214 / 255];
const PAPER: [number, number, number] = [244 / 255, 241 / 255, 234 / 255];
const MAX_SIZE = 480;
const PHI_STEP = 0.0035;
// Começa com a Europa (≈ 10° E) de frente, para que o globo parado (movimento reduzido) mostre os pontos.
const START_PHI = Math.PI - ((10 * Math.PI) / 180 - Math.PI / 2);

export default function Globe({ markers }: { markers: Marker[] }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  // Hero recria o array a cada render do servidor: só recriamos o globo se o conteúdo mudar.
  const markersKey = JSON.stringify(markers);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const home = canvas.parentElement;

    const sizeOf = () => Math.min(MAX_SIZE, canvas.offsetWidth || MAX_SIZE);
    let size = sizeOf();
    let phi = START_PHI;
    let frame = 0;

    // cobe 2.x: width/height em px CSS; o canvas real é multiplicado pelo devicePixelRatio.
    // shading 0 = cores chapadas: disco branco uniforme, pontos pretos, sem sombra nem halo.
    const globe = createGlobe(canvas, {
      devicePixelRatio: Math.min(window.devicePixelRatio || 1, 2),
      width: size,
      height: size,
      phi,
      theta: 0.25,
      dark: 0,
      diffuse: 1.1,
      shading: 0,
      mapSamples: 18000,
      mapBrightness: 2,
      mapColor: INK,
      baseColor: [1, 1, 1],
      markerColor: BLUE,
      glowColor: PAPER,
      markers: JSON.parse(markersKey) as Marker[],
    });
    // cobe envolve o canvas num <div> próprio; guardamos para desfazer na limpeza.
    const cobeWrapper = canvas.parentElement !== home ? canvas.parentElement : null;

    // cobe 2.x não tem onRender: giramos com o nosso próprio requestAnimationFrame.
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    const tick = () => {
      phi += PHI_STEP;
      globe.update({ phi });
      frame = requestAnimationFrame(tick);
    };
    const syncMotion = () => {
      cancelAnimationFrame(frame);
      frame = 0;
      if (!reduce.matches) frame = requestAnimationFrame(tick);
    };
    syncMotion();
    reduce.addEventListener("change", syncMotion);

    const resize = new ResizeObserver(() => {
      const next = sizeOf();
      if (next !== size) {
        size = next;
        globe.update({ width: size, height: size });
      }
    });
    resize.observe(canvas);

    return () => {
      cancelAnimationFrame(frame);
      reduce.removeEventListener("change", syncMotion);
      resize.disconnect();
      globe.destroy();
      // devolve o canvas ao lugar onde o React o pôs e remove o <div> do cobe
      if (cobeWrapper && home) {
        home.insertBefore(canvas, cobeWrapper);
        cobeWrapper.remove();
      }
    };
  }, [markersKey]);

  return (
    <div className="relative mx-auto aspect-square w-full max-w-[360px] min-[900px]:max-w-[480px]">
      <canvas
        ref={canvasRef}
        role="img"
        aria-label="Globo com as cidades onde há oportunidades"
        className="block h-full w-full"
      />
      {/* contorno fino do disco (a esfera ocupa 80% do canvas no cobe) */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-[10%] rounded-full border-[1.5px] border-ink"
      />
    </div>
  );
}
