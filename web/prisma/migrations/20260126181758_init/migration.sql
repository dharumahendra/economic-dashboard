-- CreateTable
CREATE TABLE "InflationData" (
    "id" TEXT NOT NULL,
    "date" TIMESTAMP(3) NOT NULL,
    "value" DOUBLE PRECISION NOT NULL,
    "category" TEXT,
    "source" TEXT NOT NULL DEFAULT 'BPS',
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "InflationData_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "InflationData_date_idx" ON "InflationData"("date");
