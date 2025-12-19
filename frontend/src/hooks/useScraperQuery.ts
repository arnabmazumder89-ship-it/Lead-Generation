import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { scraperService } from "../services/scraperService";
import { ScraperCreate } from "../types/Scraper";

export const useScrapers = () => {
  return useQuery({
    queryKey: ["scrapers"],
    queryFn: () => scraperService.listScrapers(),
  });
};

export const useScraper = (id: number) => {
  return useQuery({
    queryKey: ["scraper", id],
    queryFn: () => scraperService.getScraper(id),
    enabled: !!id,
  });
};

export const useCreateScraper = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: ScraperCreate) => scraperService.createScraper(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["scrapers"] });
    },
  });
};

export const useUpdateScraper = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<ScraperCreate> }) =>
      scraperService.updateScraper(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["scrapers"] });
    },
  });
};

export const useDeleteScraper = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => scraperService.deleteScraper(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["scrapers"] });
    },
  });
};

export const useRunScraper = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      scraperId,
      maxPages,
    }: {
      scraperId: number;
      maxPages?: number;
    }) => scraperService.runScraper(scraperId, maxPages),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({
        queryKey: ["scraper", variables.scraperId],
      });
      queryClient.invalidateQueries({
        queryKey: ["scraperRuns", variables.scraperId],
      });
    },
  });
};

export const useScraperRuns = (scraperId: number) => {
  return useQuery({
    queryKey: ["scraperRuns", scraperId],
    queryFn: () => scraperService.getScraperRuns(scraperId),
    enabled: !!scraperId,
  });
};
