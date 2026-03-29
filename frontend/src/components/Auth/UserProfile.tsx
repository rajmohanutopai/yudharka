import React from 'react';
import { useAuthContext } from './AuthProvider';
import './Auth.css';

interface UserProfileProps {
  compact?: boolean;
}

export const UserProfile: React.FC<UserProfileProps> = ({ compact = false }) => {
  const { user, signOut } = useAuthContext();

  if (!user) return null;

  const handleSignOut = async () => {
    try {
      await signOut();
    } catch (error) {
      console.error('Sign out error:', error);
    }
  };

  if (compact) {
    return (
      <div className="user-profile-compact">
        <span className="user-email">{user.displayName || user.email}</span>
        <button onClick={handleSignOut} className="sign-out-button">
          Sign Out
        </button>
      </div>
    );
  }

  return (
    <div className="user-profile">
      <div className="user-info">
        {user.photoURL && (
          <img 
            src={user.photoURL} 
            alt="Profile" 
            className="user-avatar"
          />
        )}
        <div className="user-details">
          <h3 className="user-name">{user.displayName || 'Anonymous Player'}</h3>
          <p className="user-email">{user.email}</p>
          {!user.emailVerified && (
            <span className="email-unverified">Email not verified</span>
          )}
        </div>
      </div>
      <button onClick={handleSignOut} className="sign-out-button">
        Sign Out
      </button>
    </div>
  );
};