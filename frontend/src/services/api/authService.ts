
import apiClient from "./client";

// User information returned by the backend
export interface User {
  id: string;
  full_name: string;
  email: string;
  created_at: string;
}

// Registration request
export interface RegisterRequest {
  full_name: string;
  email: string;
  password: string;
}

// Login request
export interface LoginRequest {
  email: string;
  password: string;
}

// Login response
export interface TokenResponse {
  access_token: string;
  token_type: string;
}

// Register a new user
export const registerUser = async (
  data: RegisterRequest
): Promise<User> => {
  const response = await apiClient.post<User>(
    "/api/auth/register",
    data
  );

  return response.data;
};

// Log in an existing user
export const loginUser = async (
  data: LoginRequest
): Promise<TokenResponse> => {
  const response = await apiClient.post<TokenResponse>(
    "/api/auth/login",
    data
  );

  return response.data;
};

// Get the currently authenticated user
export const getCurrentUser = async (): Promise<User> => {
  const response = await apiClient.get<User>(
    "/api/auth/me"
  );

  return response.data;
};