export interface ResizeOptions {
  maxDimension: number
  quality: number
}

export const MAX_SOURCE_IMAGE_BYTES = 12 * 1024 * 1024
export const MAX_UPLOAD_IMAGE_BYTES = 8 * 1024 * 1024
const SUPPORTED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']

export function validateImageFile(file: Pick<File, 'type' | 'size'>): 'type' | 'size' | null {
  if (!SUPPORTED_IMAGE_TYPES.includes(file.type)) return 'type'
  if (file.size > MAX_SOURCE_IMAGE_BYTES) return 'size'
  return null
}

export async function resizeImage(file: File, options: ResizeOptions): Promise<Blob> {
  if (typeof createImageBitmap === 'function') {
    const bitmap = await createImageBitmap(file)
    try {
      return await resizeCanvas(bitmap.width, bitmap.height, (context) => context.drawImage(bitmap, 0, 0), options)
    } finally {
      bitmap.close()
    }
  }

  const imageUrl = URL.createObjectURL(file)
  try {
    const image = await new Promise<HTMLImageElement>((resolve, reject) => {
      const element = new Image()
      element.onload = () => resolve(element)
      element.onerror = () => reject(new Error('Image decoding failed'))
      element.src = imageUrl
    })
    return await resizeCanvas(image.naturalWidth, image.naturalHeight, (context) => context.drawImage(image, 0, 0), options)
  } finally {
    URL.revokeObjectURL(imageUrl)
  }
}

async function resizeCanvas(
  sourceWidth: number,
  sourceHeight: number,
  draw: (context: CanvasRenderingContext2D) => void,
  options: ResizeOptions,
): Promise<Blob> {
  const scale = Math.min(1, options.maxDimension / Math.max(sourceWidth, sourceHeight))
  const width = Math.max(1, Math.round(sourceWidth * scale))
  const height = Math.max(1, Math.round(sourceHeight * scale))
    const canvas = document.createElement('canvas')
    canvas.width = width
    canvas.height = height
    const context = canvas.getContext('2d')
    if (!context) throw new Error('Canvas processing is unavailable.')
    context.save()
    context.scale(width / sourceWidth, height / sourceHeight)
    draw(context)
    context.restore()
    return await new Promise((resolve, reject) => {
      canvas.toBlob(
        (blob) => blob ? resolve(blob) : reject(new Error('Image compression failed')),
        'image/jpeg',
        options.quality,
      )
    })
}
