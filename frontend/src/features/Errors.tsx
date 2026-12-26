import { CircleCheck } from "lucide-react";
import { DataTable } from "@/components/DataTable";
import { Badge } from "@/components/ui/badge";
import type { Status } from "@/lib/api";
import { useT } from "@/lib/i18n";

export function Errors({ errors }: { errors: Status["metrics"]["errors"] }) {
  const t = useT();
  if (!errors.length)
    return (
      <p className="grid place-items-center gap-2 p-10 text-muted-foreground">
        <CircleCheck className="text-ok" />
        {t("noerror")}
      </p>
    );
  return (
    <DataTable
      data={errors}
      columns={[
        { id: "test", header: "Test case", accessorFn: (e) => e[0] },
        {
          id: "message",
          header: t("message"),
          accessorFn: (e) => e[1],
          cell: (c) => (
            <span className="whitespace-normal text-destructive">
              {c.getValue<string>()}
            </span>
          ),
        },
        {
          id: "count",
          header: t("count"),
          accessorFn: (e) => e[2],
          cell: (c) => (
            <Badge variant="destructive">{c.getValue<number>()}</Badge>
          ),
        },
        {
          id: "last",
          header: t("last"),
          accessorFn: (e) => e[3],
          cell: (c) =>
            new Date(c.getValue<number>() * 1000).toLocaleTimeString(),
        },
      ]}
    />
  );
}
