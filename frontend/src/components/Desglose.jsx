import { useMemo, useState } from "react";
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  useReactTable,
} from "@tanstack/react-table";
import { formatMoney } from "../utils/format";

const col = createColumnHelper();

const money = (v) => <span className="num mono">{formatMoney(v)}</span>;
const int = (v) => <span className="num">{v}</span>;
const pct = (v) => <span className="num">{v?.toFixed?.(2) ?? v}%</span>;
const mono = (v) => <span className="mono">{v}</span>;

// Nota: los nombres de columna tienen puntos (ej. "Precio Part.", "I.V.A.")
// que TanStack interpretaría como ruta anidada. Usamos accessorFn + id para
// acceder por clave exacta.
const byKey = (key) => (row) => row[key];

const columns = [
  col.accessor(byKey("Fecha"), { id: "Fecha", header: "Fecha", cell: (c) => mono(c.getValue()) }),
  col.accessor(byKey("Código"), { id: "Código", header: "Código", cell: (c) => mono(c.getValue()) }),
  col.accessor(byKey("Descripción"), { id: "Descripción", header: "Descripción" }),
  col.accessor(byKey("Cant"), { id: "Cant", header: "Cant", cell: (c) => int(c.getValue()) }),
  col.accessor(byKey("Precio Part."), { id: "Precio Part.", header: "Precio Part.", cell: (c) => money(c.getValue()) }),
  col.accessor(byKey("Desc (%)"), { id: "Desc (%)", header: "Desc (%)", cell: (c) => pct(c.getValue()) }),
  col.accessor(byKey("Precio Cargo"), { id: "Precio Cargo", header: "Precio Cargo", cell: (c) => money(c.getValue()) }),
  col.accessor(byKey("I.V.A."), { id: "I.V.A.", header: "I.V.A.", cell: (c) => money(c.getValue()) }),
  col.accessor(byKey("Importe"), { id: "Importe", header: "Importe", cell: (c) => money(c.getValue()) }),
  col.accessor(byKey("Saldo"), { id: "Saldo", header: "Saldo", cell: (c) => money(c.getValue()) }),
  col.accessor(byKey("Hora"), { id: "Hora", header: "Hora", cell: (c) => mono(c.getValue()) }),
  col.accessor(byKey("Usuario"), { id: "Usuario", header: "Usuario", cell: (c) => mono(c.getValue()) }),
];

const PAGE_SIZES = [25, 50, 100, 250];

export function Desglose({ cargos }) {
  const [globalFilter, setGlobalFilter] = useState("");
  const [sorting, setSorting] = useState([{ id: "Fecha", desc: false }]);
  const [pagination, setPagination] = useState({ pageIndex: 0, pageSize: 50 });

  const data = useMemo(() => cargos, [cargos]);

  const table = useReactTable({
    data,
    columns,
    state: { globalFilter, sorting, pagination },
    onGlobalFilterChange: setGlobalFilter,
    onSortingChange: setSorting,
    onPaginationChange: setPagination,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
  });

  const totalRows = data.length;
  const filteredRows = table.getFilteredRowModel().rows.length;
  const pageCount = table.getPageCount();
  const pageIndex = table.getState().pagination.pageIndex;

  return (
    <section className="panel">
      <header>
        <h2>Desglose completo de cargos</h2>
        <p className="sub">
          {totalRows} renglones del estado de cuenta. Haz clic en un encabezado para ordenar.
        </p>
      </header>

      <div className="controls">
        <input
          className="search"
          placeholder="Buscar en todas las columnas (código, descripción, usuario…)"
          value={globalFilter}
          onChange={(e) => setGlobalFilter(e.target.value)}
        />
        <label>
          Por página
          <select
            value={pagination.pageSize}
            onChange={(e) =>
              setPagination((p) => ({ ...p, pageIndex: 0, pageSize: Number(e.target.value) }))
            }
          >
            {PAGE_SIZES.map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="table-wrap">
        <table className="data-table sortable">
          <thead>
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id}>
                {hg.headers.map((h) => {
                  const sorted = h.column.getIsSorted();
                  return (
                    <th
                      key={h.id}
                      onClick={h.column.getToggleSortingHandler()}
                      className={`sortable-h ${sorted ? "sorted" : ""}`}
                      title="Click para ordenar"
                    >
                      {flexRender(h.column.columnDef.header, h.getContext())}
                      <span className="sort-indicator">
                        {sorted === "asc" ? "▲" : sorted === "desc" ? "▼" : ""}
                      </span>
                    </th>
                  );
                })}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id}>
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id}>
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
            {filteredRows === 0 && (
              <tr>
                <td colSpan={columns.length} className="empty">
                  Sin resultados para “{globalFilter}”
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="pagination">
        <span className="page-info">
          {filteredRows === totalRows
            ? `${totalRows} cargos`
            : `${filteredRows} de ${totalRows} cargos`}
          {filteredRows > 0 && (
            <>
              {" · "}
              Página {pageIndex + 1} de {Math.max(1, pageCount)}
            </>
          )}
        </span>
        <div className="page-nav">
          <button onClick={() => table.setPageIndex(0)} disabled={!table.getCanPreviousPage()}>
            «
          </button>
          <button onClick={() => table.previousPage()} disabled={!table.getCanPreviousPage()}>
            ‹
          </button>
          <button onClick={() => table.nextPage()} disabled={!table.getCanNextPage()}>
            ›
          </button>
          <button
            onClick={() => table.setPageIndex(pageCount - 1)}
            disabled={!table.getCanNextPage()}
          >
            »
          </button>
        </div>
      </div>
    </section>
  );
}
