import { useDropzone } from "react-dropzone";

export function Dropzone({ onFile, disabled, uploading }) {
  const { getRootProps, getInputProps, isDragActive, fileRejections } = useDropzone({
    accept: { "application/pdf": [".pdf"] },
    multiple: false,
    disabled,
    onDrop: (accepted) => {
      if (accepted[0]) onFile(accepted[0]);
    },
  });

  return (
    <div className="dropzone-wrap">
      <div
        {...getRootProps()}
        className={`dropzone ${isDragActive ? "active" : ""} ${disabled ? "disabled" : ""}`}
      >
        <input {...getInputProps()} />
        {uploading ? (
          <p>Procesando PDF…</p>
        ) : isDragActive ? (
          <p>Suelta el archivo aquí…</p>
        ) : (
          <>
            <p className="dz-title">Arrastra tu estado de cuenta</p>
            <p className="dz-sub">o haz clic para seleccionar un archivo PDF</p>
          </>
        )}
      </div>
      {fileRejections.length > 0 && (
        <p className="dz-error">Sólo se aceptan archivos PDF.</p>
      )}
    </div>
  );
}
