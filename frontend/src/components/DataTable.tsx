import { useState } from "react";
import {
  flexRender,
  getCoreRowModel,
  getExpandedRowModel,
  getFilteredRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type ExpandedState,
  type SortingState,
  type VisibilityState,
} from "@tanstack/react-table";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronRight,
  ChevronsDownUp,
  ChevronsUpDown,
  Columns3,
  Search,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useT } from "@/lib/i18n";

export function DataTable<T>({
  data,
  columns,
  getSubRows,
}: {
  data: T[];
  columns: ColumnDef<T>[];
  getSubRows?: (row: T) => T[];
}) {
  const t = useT();
  const [sorting, setSorting] = useState<SortingState>([]),
    [globalFilter, setFilter] = useState("");
  const [expanded, setExpanded] = useState<ExpandedState>({}),
    [columnVisibility, setVisibility] = useState<VisibilityState>({});
  const table = useReactTable({
    data,
    columns,
    getSubRows,
    state: { sorting, globalFilter, expanded, columnVisibility },
    onSortingChange: setSorting,
    onGlobalFilterChange: setFilter,
    onExpandedChange: setExpanded,
    onColumnVisibilityChange: setVisibility,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getExpandedRowModel: getExpandedRowModel(),
    filterFromLeafRows: true,
    autoResetExpanded: false,
    globalFilterFn: "includesString",
  });
  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <div className="relative">
          <Search className="absolute top-2.5 left-2 size-4 text-muted-foreground" />
          <Input
            className="w-64 pl-8"
            placeholder={t("search")}
            value={globalFilter}
            onChange={(e) => setFilter(e.target.value)}
          />
        </div>
        {getSubRows && (
          <>
            <Button
              size="icon-sm"
              variant="ghost"
              onClick={() => table.toggleAllRowsExpanded(true)}
            >
              <ChevronsUpDown />
            </Button>
            <Button
              size="icon-sm"
              variant="ghost"
              onClick={() => setExpanded({})}
            >
              <ChevronsDownUp />
            </Button>
          </>
        )}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button size="sm" variant="outline" className="ml-auto">
              <Columns3 />
              {t("columns")}
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            {table.getAllLeafColumns().map((c) => (
              <DropdownMenuCheckboxItem
                key={c.id}
                checked={c.getIsVisible()}
                onCheckedChange={(v) => c.toggleVisibility(!!v)}
              >
                {String(c.columnDef.header)}
              </DropdownMenuCheckboxItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            {table.getHeaderGroups().map((g) => (
              <TableRow key={g.id}>
                {g.headers.map((h) => {
                  const s = h.column.getIsSorted();
                  const Icon =
                    s === "asc"
                      ? ArrowUp
                      : s === "desc"
                      ? ArrowDown
                      : ArrowUpDown;
                  return (
                    <TableHead key={h.id}>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="-ml-3"
                        onClick={h.column.getToggleSortingHandler()}
                      >
                        {String(h.column.columnDef.header)}
                        <Icon />
                      </Button>
                    </TableHead>
                  );
                })}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {table.getRowModel().rows.map((row) => (
              <TableRow key={row.id} className="animate-in fade-in">
                {row.getVisibleCells().map((cell, i) => (
                  <TableCell key={cell.id}>
                    {i === 0 && getSubRows ? (
                      <span
                        className="flex items-center gap-1"
                        style={{ paddingLeft: row.depth * 18 }}
                      >
                        <button
                          onClick={row.getToggleExpandedHandler()}
                          className={row.getCanExpand() ? "" : "invisible"}
                        >
                          <ChevronRight
                            className={`size-4 transition-transform ${
                              row.getIsExpanded() ? "rotate-90" : ""
                            }`}
                          />
                        </button>
                        {flexRender(
                          cell.column.columnDef.cell,
                          cell.getContext()
                        )}
                      </span>
                    ) : (
                      flexRender(cell.column.columnDef.cell, cell.getContext())
                    )}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}
