export interface IUser {
  id: number;
  username: string;
  email: string;
  role_code: EUserRole;
  created_at: string;
  updated_at: string;
  two_factor_enabled: boolean;
}
export interface IUserCreate {
  username: string;
  email: string;
  password: string;
  confirm_password: string;
  /** Required only while the database has no users. */
  setup_token?: string | null;
}
export interface IUserUpdate {
  username: string;
  email: string;
  /** Required by the api when the password or the email changes. */
  current_password?: string;
  password?: string;
  confirm_password?: string;
}
export enum EUserRole {
  OWNER = 'OWNER',
  ADMIN = 'ADMIN',
  MEMBER = 'MEMBER',
}
