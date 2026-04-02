import { SET_GEOJSON,  DRAW_GEOJSON, UPLOAD_SHP, IS_LOADING, ACTIVE_OPTIONS_MAPS} from './types';

/** Globals */
export const setIsLoading = (payload) => ({
  type: IS_LOADING,
  payload,
});
export const setActiveOptionsMaps = (payload) => ({
  type: ACTIVE_OPTIONS_MAPS,
  payload,
});
/** Satellite Module */
export const setGeojson = (payload) => ({
  type: SET_GEOJSON,
  payload,
});
export const drawGeojson = (payload) => ({
  type: DRAW_GEOJSON,
  payload,
});
export const uploadShp = (payload) => ({
  type: UPLOAD_SHP,
  payload,
});
/** Sampling Modules */

