/*
  Warnings:

  - A unique constraint covering the columns `[date,category]` on the table `InflationData` will be added. If there are existing duplicate values, this will fail.
  - Made the column `category` on table `InflationData` required. This step will fail if there are existing NULL values in that column.

*/
-- AlterTable
ALTER TABLE "InflationData" ALTER COLUMN "category" SET NOT NULL;

-- CreateTable
CREATE TABLE "ExchangeRate" (
    "id" TEXT NOT NULL,
    "date" TIMESTAMP(3) NOT NULL,
    "currency" TEXT NOT NULL,
    "buyRate" DOUBLE PRECISION NOT NULL,
    "sellRate" DOUBLE PRECISION NOT NULL,
    "source" TEXT NOT NULL DEFAULT 'BI',
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "ExchangeRate_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "GDPData" (
    "id" TEXT NOT NULL,
    "date" TIMESTAMP(3) NOT NULL,
    "value" DOUBLE PRECISION NOT NULL,
    "growth" DOUBLE PRECISION,
    "source" TEXT NOT NULL DEFAULT 'BPS',
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "GDPData_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "CommodityPrice" (
    "id" TEXT NOT NULL,
    "date" TIMESTAMP(3) NOT NULL,
    "commodity" TEXT NOT NULL,
    "price" DOUBLE PRECISION NOT NULL,
    "unit" TEXT NOT NULL,
    "source" TEXT NOT NULL,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "CommodityPrice_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "ExchangeRate_date_currency_idx" ON "ExchangeRate"("date", "currency");

-- CreateIndex
CREATE UNIQUE INDEX "ExchangeRate_date_currency_key" ON "ExchangeRate"("date", "currency");

-- CreateIndex
CREATE INDEX "GDPData_date_idx" ON "GDPData"("date");

-- CreateIndex
CREATE UNIQUE INDEX "GDPData_date_key" ON "GDPData"("date");

-- CreateIndex
CREATE INDEX "CommodityPrice_date_commodity_idx" ON "CommodityPrice"("date", "commodity");

-- CreateIndex
CREATE UNIQUE INDEX "CommodityPrice_date_commodity_key" ON "CommodityPrice"("date", "commodity");

-- CreateIndex
CREATE UNIQUE INDEX "InflationData_date_category_key" ON "InflationData"("date", "category");
