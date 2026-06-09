import { prisma } from "@/lib/prisma";
import "dotenv/config";

async function main() {
  console.log("Hapus semua data Exchange Rates...");

  try {
    const deleteRate = prisma.exchangeRate.deleteMany();
    await prisma.$transaction([deleteRate]);

    console.log("Database Exchange Rates terhapus.");
  } catch (error) {
    console.error("Gagal menghapus data:", error);
  } finally {
    await prisma.$disconnect();
  }
}

main();
