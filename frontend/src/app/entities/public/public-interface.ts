export interface IVersion {
  image_version: string;
}

/** Public Iconify API. Also the value used when the setting is absent. */
export const ICON_SEARCH_API_DEFAULT = 'https://api.iconify.design';

export enum EPublicSettingKey {
  ALLOW_REGISTRATION = 'ALLOW_REGISTRATION',
  SMTP_DISABLED = 'SMTP_DISABLED',
  TWO_FACTOR_AVAILABLE = 'TWO_FACTOR_AVAILABLE',
  ICON_SEARCH_API_URL = 'ICON_SEARCH_API_URL',
  OWNER_SETUP_REQUIRED = 'OWNER_SETUP_REQUIRED',
}
export interface TPublicSettingValueType {
  [EPublicSettingKey.ALLOW_REGISTRATION]: boolean;
  [EPublicSettingKey.SMTP_DISABLED]: boolean;
  [EPublicSettingKey.TWO_FACTOR_AVAILABLE]: boolean;
  [EPublicSettingKey.ICON_SEARCH_API_URL]: string;
  [EPublicSettingKey.OWNER_SETUP_REQUIRED]: boolean;
  [K: string]: unknown;
}
export interface IPublicSettingsItem<
  T extends EPublicSettingKey | string = string,
  R extends TPublicSettingValueType[T] = TPublicSettingValueType[T],
> {
  key: T;
  value: R;
}
