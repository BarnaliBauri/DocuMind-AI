
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import {
  getCurrentUser,
  loginUser,
  registerUser,
  type LoginRequest,
  type RegisterRequest,
  type User,
} from "../services/api/authService";

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (data: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<User>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(
  undefined
);

interface AuthProviderProps {
  children: ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Restore the user's session when the app starts
  useEffect(() => {
    const restoreSession = async () => {
      const token = sessionStorage.getItem("documind_access_token");

      if (!token) {
        setIsLoading(false);
        return;
      }

      try {
        const currentUser = await getCurrentUser();
        setUser(currentUser);
      } catch {
        sessionStorage.removeItem("documind_access_token");
        setUser(null);
      } finally {
        setIsLoading(false);
      }
    };

    restoreSession();
  }, []);

  // Authenticate an existing user
  const login = async (data: LoginRequest): Promise<void> => {
    const response = await loginUser(data);

    sessionStorage.setItem(
      "documind_access_token",
      response.access_token
    );

    try {
      const currentUser = await getCurrentUser();
      setUser(currentUser);
    } catch (error) {
      sessionStorage.removeItem("documind_access_token");
      setUser(null);
      throw error;
    }
  };

  // Register a new user
  const register = async (
    data: RegisterRequest
  ): Promise<User> => {
    return await registerUser(data);
  };

  // Log out the current user
  const logout = () => {
    sessionStorage.removeItem("documind_access_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: user !== null,
        isLoading,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// Access authentication state from any component
export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error(
      "useAuth must be used inside an AuthProvider"
    );
  }

  return context;
}