import axios from "axios";

// Mismo dominio: en dev, Vite proxy-ea /api al backend en :8000.
// En producción (Vercel), /api lo sirve la función Python en api/index.py.
export async function uploadPdf(file) {
  const form = new FormData();
  form.append("file", file);
  const res = await axios.post("/api/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}
