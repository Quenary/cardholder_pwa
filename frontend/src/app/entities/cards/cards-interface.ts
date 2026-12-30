import { TypeToString } from 'src/app/shared/types/type-to-string';

export interface ICardBase {
  code: string;
  code_type: string;
  name: string;
  description: string;
  color: string;
  is_favorite?: boolean;
  used_at?: string;
  holder_id?: number | null;
  notes?: string | null;
}
export interface ICard extends ICardBase {
  id: number;
  created_at: string;
  updated_at: string;
  /** Server-side flag; the image itself is fetched from /cards/{id}/logo */
  has_logo?: boolean;
}
export const ECardFieldType: { [K in keyof ICard]: TypeToString<ICard[K]> } = {
  id: 'number',
  code: 'string',
  code_type: 'string',
  name: 'string',
  description: 'string',
  color: 'string',
  is_favorite: 'boolean',
  used_at: 'date',
  created_at: 'date',
  updated_at: 'date',
  has_logo: 'boolean',
  holder_id: 'number',
  notes: 'string',
};
