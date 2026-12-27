import { Prisma } from "@prisma/client";

const TABLE_MISSING = "P2021";

/** Null while the migration that creates the pipeline's tables has not been applied yet. */
export async function ifMigrated<T>(query: Promise<T>): Promise<T | null> {
  try {
    return await query;
  } catch (error) {
    if (
      error instanceof Prisma.PrismaClientKnownRequestError &&
      error.code === TABLE_MISSING
    ) {
      return null;
    }
    throw error;
  }
}
