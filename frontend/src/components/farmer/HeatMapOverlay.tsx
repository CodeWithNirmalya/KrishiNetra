import { useEffect, useRef, useState } from 'react'

/** Blue -> cyan -> yellow -> red, the usual heat-map scale. */
const STOPS = [[0, 0, 255], [0, 255, 255], [255, 255, 0], [255, 0, 0]]

function colour(value: number): [number, number, number] {
  const scaled = value * (STOPS.length - 1)
  const low = Math.min(STOPS.length - 2, Math.floor(scaled))
  const mix = scaled - low
  return [0, 1, 2].map((c) => STOPS[low][c] * (1 - mix) + STOPS[low + 1][c] * mix) as [number, number, number]
}

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => resolve(image)
    image.onerror = reject
    image.src = src
  })
}

interface Props {
  photoUrl: string
  heatmapB64: string
  alt: string
}

/**
 * The backend sends Grad-CAM as a grey picture (white = where the model looked most).
 * This paints it in colour over the farmer's own photo, with a switch to compare.
 */
export default function HeatMapOverlay({ photoUrl, heatmapB64, alt }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [showHeat, setShowHeat] = useState(true)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let cancelled = false
    Promise.all([loadImage(photoUrl), loadImage(`data:image/png;base64,${heatmapB64}`)])
      .then(([photo, grey]) => {
        const canvas = canvasRef.current
        if (cancelled || !canvas) return
        canvas.width = photo.naturalWidth
        canvas.height = photo.naturalHeight
        const pen = canvas.getContext('2d')
        if (!pen) return
        pen.drawImage(photo, 0, 0)
        if (!showHeat) return
        const layer = document.createElement('canvas')
        layer.width = grey.naturalWidth
        layer.height = grey.naturalHeight
        const layerPen = layer.getContext('2d')
        if (!layerPen) return
        layerPen.drawImage(grey, 0, 0)
        const pixels = layerPen.getImageData(0, 0, layer.width, layer.height)
        for (let i = 0; i < pixels.data.length; i += 4) {
          const value = pixels.data[i] / 255
          const [r, g, b] = colour(value)
          pixels.data.set([r, g, b, Math.round(40 + value * 150)], i)
        }
        layerPen.putImageData(pixels, 0, 0)
        // The model sees a square crop of the whole photo, so stretching the layer back lines it up.
        pen.drawImage(layer, 0, 0, canvas.width, canvas.height)
      })
      .catch(() => { if (!cancelled) setFailed(true) })
    return () => { cancelled = true }
  }, [photoUrl, heatmapB64, showHeat])

  if (failed) return null
  return (
    <figure className="heatmap-figure">
      <canvas ref={canvasRef} role="img" aria-label={alt} />
      <figcaption>
        <label className="toggle-row heatmap-toggle">
          <input type="checkbox" checked={showHeat} onChange={(event) => setShowHeat(event.target.checked)} />
          <span>Show heat-map</span>
        </label>
        <span className="heatmap-scale" aria-hidden="true"><span>Less</span><i /><span>More</span></span>
        <small>Red and yellow areas are where the model looked most to decide. It is not a measure of how much of the leaf is infected.</small>
      </figcaption>
    </figure>
  )
}
