"use client";

import {
  flexRender,
  getCoreRowModel,
  useReactTable,
  type ColumnDef,
} from "@tanstack/react-table";

export function DataTable<T>({
  columns,
  data,
  emptyText = "No records found.",
}: {
  columns: ColumnDef<T, unknown>[];
  data: T[];
  emptyText?: string;
}) {
  const table = useReactTable({
    data,
    columns,
    getCoreRowModel: getCoreRowModel(),
  });

  if (!data.length) {
    return (
      <div className="rounded-xl border border-charcoal/10 bg-white/80 p-8 text-center text-sm text-charcoal/65">
        {emptyText}
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-charcoal/10 bg-white/95">
      <table className="w-full border-collapse text-left text-sm">
        <thead className="border-b border-charcoal/10 bg-sand/50 text-xs uppercase tracking-wider text-charcoal/75">
          {table.getHeaderGroups().map((hg) => (
            <tr key={hg.id}>
              {hg.headers.map((header) => (
                <th key={header.id} className="px-4 py-3 font-semibold">
                  {header.isPlaceholder
                    ? null
                    : flexRender(header.column.columnDef.header, header.getContext())}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody className="divide-y divide-charcoal/8">
          {table.getRowModel().rows.map((row) => (
            <tr key={row.id} className="hover:bg-ivory/60">
              {row.getVisibleCells().map((cell) => (
                <td key={cell.id} className="px-4 py-3 align-middle">
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
