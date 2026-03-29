import {
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  signInWithPopup,
  GoogleAuthProvider,
  signOut,
  onAuthStateChanged,
  User,
  updateProfile,
  sendPasswordResetEmail,
  sendEmailVerification,
  UserCredential
} from 'firebase/auth';
import { auth } from '../config/firebase';

export interface AuthUser {
  uid: string;
  email: string | null;
  displayName: string | null;
  photoURL: string | null;
  emailVerified: boolean;
}

class FirebaseAuthService {
  private googleProvider: GoogleAuthProvider;
  
  constructor() {
    this.googleProvider = new GoogleAuthProvider();
  }
  
  // Convert Firebase User to AuthUser
  private toAuthUser(user: User): AuthUser {
    return {
      uid: user.uid,
      email: user.email,
      displayName: user.displayName,
      photoURL: user.photoURL,
      emailVerified: user.emailVerified
    };
  }
  
  // Sign up with email and password
  async signUpWithEmail(email: string, password: string, displayName?: string): Promise<AuthUser> {
    try {
      const userCredential = await createUserWithEmailAndPassword(auth, email, password);
      
      // Update display name if provided
      if (displayName && userCredential.user) {
        await updateProfile(userCredential.user, { displayName });
      }
      
      // Send verification email
      await this.sendVerificationEmail();
      
      return this.toAuthUser(userCredential.user);
    } catch (error: any) {
      console.error('[Firebase Auth] Sign up error:', error);
      throw this.handleAuthError(error);
    }
  }
  
  // Sign in with email and password
  async signInWithEmail(email: string, password: string): Promise<AuthUser> {
    try {
      const userCredential = await signInWithEmailAndPassword(auth, email, password);
      return this.toAuthUser(userCredential.user);
    } catch (error: any) {
      console.error('[Firebase Auth] Sign in error:', error);
      throw this.handleAuthError(error);
    }
  }
  
  // Sign in with Google
  async signInWithGoogle(): Promise<AuthUser> {
    try {
      const result = await signInWithPopup(auth, this.googleProvider);
      return this.toAuthUser(result.user);
    } catch (error: any) {
      console.error('[Firebase Auth] Google sign in error:', error);
      throw this.handleAuthError(error);
    }
  }
  
  // Sign out
  async signOut(): Promise<void> {
    try {
      await signOut(auth);
    } catch (error: any) {
      console.error('[Firebase Auth] Sign out error:', error);
      throw this.handleAuthError(error);
    }
  }
  
  // Get current user
  getCurrentUser(): AuthUser | null {
    const user = auth.currentUser;
    return user ? this.toAuthUser(user) : null;
  }
  
  // Get ID token for API authentication
  async getIdToken(): Promise<string | null> {
    const user = auth.currentUser;
    if (!user) return null;
    
    try {
      return await user.getIdToken();
    } catch (error) {
      console.error('[Firebase Auth] Get ID token error:', error);
      return null;
    }
  }
  
  // Send password reset email
  async sendPasswordResetEmail(email: string): Promise<void> {
    try {
      await sendPasswordResetEmail(auth, email);
    } catch (error: any) {
      console.error('[Firebase Auth] Password reset error:', error);
      throw this.handleAuthError(error);
    }
  }
  
  // Send email verification
  async sendVerificationEmail(): Promise<void> {
    const user = auth.currentUser;
    if (!user) throw new Error('No user logged in');
    
    try {
      await sendEmailVerification(user);
    } catch (error: any) {
      console.error('[Firebase Auth] Email verification error:', error);
      throw this.handleAuthError(error);
    }
  }
  
  // Subscribe to auth state changes
  onAuthStateChanged(callback: (user: AuthUser | null) => void): () => void {
    return onAuthStateChanged(auth, (user) => {
      callback(user ? this.toAuthUser(user) : null);
    });
  }
  
  // Handle Firebase auth errors
  private handleAuthError(error: any): Error {
    const errorCode = error.code;
    const errorMessages: Record<string, string> = {
      'auth/email-already-in-use': 'This email is already registered.',
      'auth/invalid-email': 'Invalid email address.',
      'auth/operation-not-allowed': 'Email/password accounts are not enabled.',
      'auth/weak-password': 'Password is too weak. Please use at least 6 characters.',
      'auth/user-disabled': 'This account has been disabled.',
      'auth/user-not-found': 'No account found with this email.',
      'auth/wrong-password': 'Incorrect password.',
      'auth/invalid-credential': 'Invalid email or password.',
      'auth/popup-blocked': 'Sign-in popup was blocked. Please allow popups and try again.',
      'auth/popup-closed-by-user': 'Sign-in was cancelled.',
      'auth/account-exists-with-different-credential': 'An account already exists with the same email address but different sign-in credentials.',
      'auth/network-request-failed': 'Network error. Please check your connection.',
      'auth/too-many-requests': 'Too many failed attempts. Please try again later.',
      'auth/requires-recent-login': 'Please sign in again to complete this action.'
    };
    
    return new Error(errorMessages[errorCode] || error.message);
  }
}

export const firebaseAuthService = new FirebaseAuthService();