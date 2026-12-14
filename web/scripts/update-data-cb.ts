import { fetchExchangeRate } from "@/services/economic/exchangerate-api";
import {
  fetchInflationFromWB,
  fetchGDPFromWB,
} from "@/services/economic/worldbank-api";
import axios from "axios";
import { prisma } from "@/lib/prisma";
