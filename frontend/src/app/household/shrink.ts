/** A smaller JPEG of a phone photo: quicker to upload, lighter in memory. */
export async function shrink(file: File, maxSide = 2200): Promise<Blob> {
  try {
    const image = await createImageBitmap(file);
    const scale = Math.min(1, maxSide / Math.max(image.width, image.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(image.width * scale);
    canvas.height = Math.round(image.height * scale);
    canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
    image.close();
    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob(resolve, 'image/jpeg', 0.9),
    );
    return blob && blob.size < file.size ? blob : file;
  } catch {
    // A format the browser cannot draw goes to the server as it is.
    return file;
  }
}
