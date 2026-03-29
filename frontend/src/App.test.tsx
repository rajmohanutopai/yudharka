import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter } from 'react-router-dom';
import App from './App';

// Mock components
vi.mock('./components/GameRoom', () => ({
  default: () => <div>Game Room Component</div>
}));

vi.mock('./components/GameLobby', () => ({
  default: () => <div>Game Lobby Component</div>
}));

vi.mock('./services/auth', () => ({
  useAuth: () => ({
    user: { id: 'test-user', email: 'test@example.com' },
    loading: false,
    signIn: vi.fn(),
    signOut: vi.fn(),
  }),
}));

describe('App', () => {
  const createWrapper = () => {
    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    });

    return ({ children }: { children: React.ReactNode }) => (
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          {children}
        </BrowserRouter>
      </QueryClientProvider>
    );
  };

  it('renders without crashing', () => {
    render(<App />, { wrapper: createWrapper() });
    expect(screen.getByText(/Yudharka/i)).toBeInTheDocument();
  });

  it('shows loading state when auth is loading', () => {
    vi.mock('./services/auth', () => ({
      useAuth: () => ({
        user: null,
        loading: true,
        signIn: vi.fn(),
        signOut: vi.fn(),
      }),
    }));

    render(<App />, { wrapper: createWrapper() });
    expect(screen.getByText(/Loading.../i)).toBeInTheDocument();
  });

  it('renders navigation links', () => {
    render(<App />, { wrapper: createWrapper() });
    
    expect(screen.getByText(/Home/i)).toBeInTheDocument();
    expect(screen.getByText(/Games/i)).toBeInTheDocument();
    expect(screen.getByText(/Profile/i)).toBeInTheDocument();
  });

  it('renders footer', () => {
    render(<App />, { wrapper: createWrapper() });
    
    expect(screen.getByText(/© 2024 Yudharka/i)).toBeInTheDocument();
  });

  it('renders main content area', () => {
    const { container } = render(<App />, { wrapper: createWrapper() });
    
    const main = container.querySelector('main');
    expect(main).toBeInTheDocument();
  });
});