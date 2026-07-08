import { apiUrl, parseApiError } from "@/lib/api";

export type DeliveryListItem = {
  segment_id: string;
  session_id: string;
  session_title: string;
  seq: number;
  job_id: string;
  summary_type: string | null;
  summary_preview: string;
  sent_at: string | null;
  review_notes: string | null;
};

export type DeliveriesResponse = {
  total: number;
  limit: number;
  offset: number;
  deliveries: DeliveryListItem[];
};

export async function fetchDeliveries(): Promise<DeliveriesResponse> {
  const response = await fetch(apiUrl("/api/deliveries?limit=30"));
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "발송 결과 목록을 불러오지 못했습니다."));
  }
  return data as DeliveriesResponse;
}

export async function fetchDelivery(segmentId: string) {
  const response = await fetch(apiUrl(`/api/deliveries/${segmentId}`));
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "발송 결과를 불러오지 못했습니다."));
  }
  return data;
}
