-- CreateTable
CREATE TABLE "Series" (
    "id" TEXT NOT NULL,
    "name" TEXT NOT NULL,
    "unit" TEXT NOT NULL,
    "frequency" TEXT NOT NULL,
    "source" TEXT NOT NULL,
    "license" TEXT NOT NULL,
    "description" TEXT NOT NULL,
    "headline" BOOLEAN NOT NULL,
    "newestPeriod" DATE NOT NULL,
    "lastChange" TIMESTAMPTZ(6) NOT NULL,

    CONSTRAINT "Series_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "Observation" (
    "seriesId" TEXT NOT NULL,
    "periodStart" DATE NOT NULL,
    "periodEnd" DATE NOT NULL,
    "value" DOUBLE PRECISION NOT NULL,
    "knownFrom" TIMESTAMPTZ(6) NOT NULL,
    "knownFromEstimated" BOOLEAN NOT NULL,

    CONSTRAINT "Observation_pkey" PRIMARY KEY ("seriesId","periodStart")
);

-- CreateTable
CREATE TABLE "ObservationRevision" (
    "seriesId" TEXT NOT NULL,
    "periodStart" DATE NOT NULL,
    "knownFrom" TIMESTAMPTZ(6) NOT NULL,
    "knownUntil" TIMESTAMPTZ(6),
    "value" DOUBLE PRECISION NOT NULL,
    "knownFromEstimated" BOOLEAN NOT NULL,
    "source" TEXT NOT NULL,

    CONSTRAINT "ObservationRevision_pkey" PRIMARY KEY ("seriesId","periodStart","knownFrom")
);

-- CreateTable
CREATE TABLE "FoodPriceWeekly" (
    "commodity" TEXT NOT NULL,
    "region" TEXT NOT NULL,
    "weekStart" DATE NOT NULL,
    "price" DOUBLE PRECISION NOT NULL,
    "days" INTEGER NOT NULL,

    CONSTRAINT "FoodPriceWeekly_pkey" PRIMARY KEY ("commodity","region","weekStart")
);

-- CreateTable
CREATE TABLE "PipelineRun" (
    "id" TEXT NOT NULL,
    "startedAt" TIMESTAMPTZ(3) NOT NULL,
    "finishedAt" TIMESTAMPTZ(3) NOT NULL,
    "status" TEXT NOT NULL,
    "inserted" INTEGER NOT NULL,
    "revised" INTEGER NOT NULL,
    "unchanged" INTEGER NOT NULL,
    "lakeCommit" TEXT,

    CONSTRAINT "PipelineRun_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "DataQualityCheck" (
    "runId" TEXT NOT NULL,
    "position" INTEGER NOT NULL,
    "source" TEXT NOT NULL,
    "check" TEXT NOT NULL,
    "level" TEXT NOT NULL,
    "detail" TEXT NOT NULL,

    CONSTRAINT "DataQualityCheck_pkey" PRIMARY KEY ("runId","position")
);

-- CreateIndex
CREATE INDEX "Series_source_idx" ON "Series"("source");

-- CreateIndex
CREATE INDEX "PipelineRun_startedAt_idx" ON "PipelineRun"("startedAt");

-- AddForeignKey
ALTER TABLE "Observation" ADD CONSTRAINT "Observation_seriesId_fkey" FOREIGN KEY ("seriesId") REFERENCES "Series"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "DataQualityCheck" ADD CONSTRAINT "DataQualityCheck_runId_fkey" FOREIGN KEY ("runId") REFERENCES "PipelineRun"("id") ON DELETE CASCADE ON UPDATE CASCADE;
