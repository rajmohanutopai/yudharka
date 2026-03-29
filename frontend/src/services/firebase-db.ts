import {
  collection,
  doc,
  getDoc,
  getDocs,
  setDoc,
  updateDoc,
  deleteDoc,
  query,
  where,
  orderBy,
  limit,
  QueryConstraint,
  DocumentData,
  Timestamp,
  serverTimestamp
} from 'firebase/firestore';
import { db } from '../config/firebase';

export interface UserProfile {
  uid: string;
  email: string;
  displayName?: string;
  photoURL?: string;
  gamesPlayed: number;
  gamesWon: number;
  rating: number;
  createdAt: Timestamp;
  updatedAt: Timestamp;
}

export interface GameRecord {
  id: string;
  whitePlayerId: string;
  blackPlayerId: string;
  winnerId?: string;
  status: 'waiting' | 'active' | 'completed' | 'resigned';
  moves: any[]; // Move history
  startedAt?: Timestamp;
  completedAt?: Timestamp;
  createdAt: Timestamp;
  updatedAt: Timestamp;
}

class FirebaseDbService {
  // User Profile Methods
  async createUserProfile(uid: string, email: string, displayName?: string): Promise<void> {
    const userRef = doc(db, 'users', uid);
    const profile: UserProfile = {
      uid,
      email,
      displayName: displayName || email.split('@')[0],
      gamesPlayed: 0,
      gamesWon: 0,
      rating: 1200, // Starting ELO rating
      createdAt: serverTimestamp() as Timestamp,
      updatedAt: serverTimestamp() as Timestamp
    };
    
    await setDoc(userRef, profile);
  }
  
  async getUserProfile(uid: string): Promise<UserProfile | null> {
    const userRef = doc(db, 'users', uid);
    const userSnap = await getDoc(userRef);
    
    if (userSnap.exists()) {
      return userSnap.data() as UserProfile;
    }
    return null;
  }
  
  async updateUserProfile(uid: string, updates: Partial<UserProfile>): Promise<void> {
    const userRef = doc(db, 'users', uid);
    await updateDoc(userRef, {
      ...updates,
      updatedAt: serverTimestamp()
    });
  }
  
  // Game Record Methods
  async createGameRecord(whitePlayerId: string, blackPlayerId: string): Promise<string> {
    const gamesRef = collection(db, 'games');
    const gameDoc = doc(gamesRef);
    
    const gameRecord: GameRecord = {
      id: gameDoc.id,
      whitePlayerId,
      blackPlayerId,
      status: 'waiting',
      moves: [],
      createdAt: serverTimestamp() as Timestamp,
      updatedAt: serverTimestamp() as Timestamp
    };
    
    await setDoc(gameDoc, gameRecord);
    return gameDoc.id;
  }
  
  async getGameRecord(gameId: string): Promise<GameRecord | null> {
    const gameRef = doc(db, 'games', gameId);
    const gameSnap = await getDoc(gameRef);
    
    if (gameSnap.exists()) {
      return gameSnap.data() as GameRecord;
    }
    return null;
  }
  
  async updateGameRecord(gameId: string, updates: Partial<GameRecord>): Promise<void> {
    const gameRef = doc(db, 'games', gameId);
    await updateDoc(gameRef, {
      ...updates,
      updatedAt: serverTimestamp()
    });
  }
  
  async getUserGames(userId: string, limitCount: number = 10): Promise<GameRecord[]> {
    const gamesRef = collection(db, 'games');
    const q = query(
      gamesRef,
      where('status', '==', 'completed'),
      where('whitePlayerId', '==', userId),
      orderBy('completedAt', 'desc'),
      limit(limitCount)
    );
    
    const q2 = query(
      gamesRef,
      where('status', '==', 'completed'),
      where('blackPlayerId', '==', userId),
      orderBy('completedAt', 'desc'),
      limit(limitCount)
    );
    
    const [whiteGamesSnap, blackGamesSnap] = await Promise.all([
      getDocs(q),
      getDocs(q2)
    ]);
    
    const games: GameRecord[] = [];
    whiteGamesSnap.forEach(doc => games.push(doc.data() as GameRecord));
    blackGamesSnap.forEach(doc => games.push(doc.data() as GameRecord));
    
    // Sort combined results by completedAt
    return games.sort((a, b) => 
      (b.completedAt?.toMillis() || 0) - (a.completedAt?.toMillis() || 0)
    ).slice(0, limitCount);
  }
  
  async getActiveGames(userId: string): Promise<GameRecord[]> {
    const gamesRef = collection(db, 'games');
    const q = query(
      gamesRef,
      where('status', 'in', ['waiting', 'active']),
      where('whitePlayerId', '==', userId)
    );
    
    const q2 = query(
      gamesRef,
      where('status', 'in', ['waiting', 'active']),
      where('blackPlayerId', '==', userId)
    );
    
    const [whiteGamesSnap, blackGamesSnap] = await Promise.all([
      getDocs(q),
      getDocs(q2)
    ]);
    
    const games: GameRecord[] = [];
    whiteGamesSnap.forEach(doc => games.push(doc.data() as GameRecord));
    blackGamesSnap.forEach(doc => games.push(doc.data() as GameRecord));
    
    return games;
  }
  
  // Leaderboard Methods
  async getLeaderboard(limitCount: number = 10): Promise<UserProfile[]> {
    const usersRef = collection(db, 'users');
    const q = query(
      usersRef,
      orderBy('rating', 'desc'),
      limit(limitCount)
    );
    
    const snapshot = await getDocs(q);
    const users: UserProfile[] = [];
    snapshot.forEach(doc => users.push(doc.data() as UserProfile));
    
    return users;
  }
}

export const firebaseDbService = new FirebaseDbService();