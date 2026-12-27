import type { Metadata } from "next";
import { PipelinePage } from "@/app/pipeline/Pipeline";

export const metadata: Metadata = {
  title: "Status data",
  description:
    "Kapan data Indonesia360 terakhir diperbarui, sumber mana yang terlambat, dan angka mana yang pernah direvisi.",
};

export const revalidate = 600;

export default function Page() {
  return <PipelinePage />;
}
