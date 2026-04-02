import { SET_GEOJSON,DRAW_GEOJSON, UPLOAD_SHP, IS_LOADING, ACTIVE_OPTIONS_MAPS} from '../actions/types';

const initialState = {
    /** Globals */
    maps: [],
    // activar spinner para experiencia de usuario cuando se consulta un servicio
    isLoading:undefined,
    // activar controles dentro del mapa a partir de las opciones dentro de los módulos
    isActiveOptionsMaps: {module:'satellite',isActive:false},
    /** Satellite Module */
    drawMaps:undefined,
    shpFile:undefined,
    /** Sampling Modules */
};

export const mapsReducer = (state = initialState, action) => {
    switch (action.type) {
        /** Globals */
        case IS_LOADING:
            return { ...state, isLoading: action.payload };
        case ACTIVE_OPTIONS_MAPS:
            return { ...state, isActiveOptionsMaps: action.payload };
        /** Satellite Module */
        case SET_GEOJSON:
            return { ...state, maps: action.payload };
        case DRAW_GEOJSON:
            return { ...state, drawMaps: action.payload };
        case UPLOAD_SHP:
            return { ...state, shpFile: action.payload };
        /** Sampling Modules */
        default:
            return state;
    }
};