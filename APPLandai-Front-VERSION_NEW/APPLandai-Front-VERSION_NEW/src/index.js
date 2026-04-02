import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { mapsReducer } from './reducers/maps';
import { Provider } from 'react-redux';
import { legacy_createStore as createStore } from 'redux';
import { GoogleOAuthProvider } from '@react-oauth/google';

const root = ReactDOM.createRoot(document.getElementById('root'));
const CLIENT_ID = process.env['REACT_APP_GOOGLE_CLIENT_ID']
const store = createStore(
    mapsReducer,
    window.__REDUX_DEVTOOLS_EXTENSION__ && window.__REDUX_DEVTOOLS_EXTENSION__()
);

root.render(
<GoogleOAuthProvider clientId={CLIENT_ID}>
    <React.StrictMode>
        <Provider store={store}>
            <App />
        </Provider>
    </React.StrictMode>
</GoogleOAuthProvider>
);
