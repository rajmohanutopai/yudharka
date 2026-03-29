import { useState, useEffect } from 'react';
import { firebaseAuthService, AuthUser } from '../services/firebase-auth';
import { firebaseDbService } from '../services/firebase-db';
import { apiService } from '../services/api';

interface UseAuthReturn {
  user: AuthUser | null;
  loading: boolean;
  error: string | null;
  signUp: (email: string, password: string, displayName?: string) => Promise<void>;
  signIn: (email: string, password: string) => Promise<void>;
  signInWithGoogle: () => Promise<void>;
  signOut: () => Promise<void>;
  sendPasswordReset: (email: string) => Promise<void>;
  sendVerificationEmail: () => Promise<void>;
}

export const useAuth = (): UseAuthReturn => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Subscribe to auth state changes
    const unsubscribe = firebaseAuthService.onAuthStateChanged(async (firebaseUser) => {
      setUser(firebaseUser);
      
      if (firebaseUser) {
        // Get the ID token and set it in the API service
        const token = await firebaseAuthService.getIdToken();
        if (token) {
          apiService.setToken(token);
        }
        
        // Check if user profile exists, create if not
        try {
          const profile = await firebaseDbService.getUserProfile(firebaseUser.uid);
          if (!profile && firebaseUser.email) {
            await firebaseDbService.createUserProfile(
              firebaseUser.uid,
              firebaseUser.email,
              firebaseUser.displayName || undefined
            );
          }
        } catch (error) {
          console.error('Error checking/creating user profile:', error);
        }
      } else {
        // Clear the token when user signs out
        apiService.setToken('');
      }
      
      setLoading(false);
    });

    return () => unsubscribe();
  }, []);

  const handleAuthAction = async (action: () => Promise<any>) => {
    setError(null);
    try {
      await action();
    } catch (err: any) {
      setError(err.message);
      throw err;
    }
  };

  const signUp = async (email: string, password: string, displayName?: string) => {
    await handleAuthAction(() => firebaseAuthService.signUpWithEmail(email, password, displayName));
  };

  const signIn = async (email: string, password: string) => {
    await handleAuthAction(() => firebaseAuthService.signInWithEmail(email, password));
  };

  const signInWithGoogle = async () => {
    await handleAuthAction(() => firebaseAuthService.signInWithGoogle());
  };

  const signOut = async () => {
    await handleAuthAction(() => firebaseAuthService.signOut());
  };

  const sendPasswordReset = async (email: string) => {
    await handleAuthAction(() => firebaseAuthService.sendPasswordResetEmail(email));
  };

  const sendVerificationEmail = async () => {
    await handleAuthAction(() => firebaseAuthService.sendVerificationEmail());
  };

  return {
    user,
    loading,
    error,
    signUp,
    signIn,
    signInWithGoogle,
    signOut,
    sendPasswordReset,
    sendVerificationEmail
  };
};