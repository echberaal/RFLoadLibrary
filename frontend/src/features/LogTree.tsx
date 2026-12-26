import { DataTable } from "@/components/DataTable";
import { Badge } from "@/components/ui/badge";
import { usePoll, type Node } from "@/lib/api";
import { useT } from "@/lib/i18n";

export function LogTree() {
  const t = useT(),
    nodes = usePoll<Node[]>("/tree", 2000) ?? [];
  const times = [t("avg"), "Min", "Max", "P50", "P80", "P90", "P95"],
    index = [1, 0, 6, 2, 3, 4, 5];
  return (
    <section className="space-y-2">
      <h2 className="font-medium">Test Execution Log</h2>
      <DataTable
        data={nodes}
        getSubRows={(n) => n.ch}
        columns={[
          {
            id: "element",
            header: t("element"),
            accessorFn: (n) => `${n.k} ${n.n}`,
            cell: ({ row: { original: n } }) => (
              <>
                <Badge variant={n.c[1] ? "destructive" : "secondary"}>
                  {n.k}
                </Badge>
                {n.n}
              </>
            ),
          },
          { id: "pass", header: "Pass", accessorFn: (n) => n.c[0] },
          { id: "fail", header: "Fail", accessorFn: (n) => n.c[1] },
          ...times.map((header, i) => ({
            id: header,
            header: `${header} (s)`,
            accessorFn: (n: Node) => n.s?.[index[i]] ?? 0,
          })),
        ]}
      />
    </section>
  );
}
