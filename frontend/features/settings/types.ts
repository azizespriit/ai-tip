export interface IntegrationConfigCreate {
  provider: "trello";
  api_key: string;
  token?: string;
  board_id?: string;
  list_id?: string;
}

export interface IntegrationConfigResponse {
  id: string;
  provider: string;
  board_id: string | null;
  list_id: string | null;
  is_active: boolean;
  last_verified_at: string | null;
  created_at: string;
}
