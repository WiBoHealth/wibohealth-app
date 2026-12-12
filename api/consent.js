// Cookie banner choice (js/consent.js): sets the first-party cookie wibo_consent from the server, for every path, 6 months.
// js/consent.js also writes it from the page, but Safari limits cookies written by scripts to 7 days (1 day after a visit
// from a link with tracking parameters); a cookie set by the site's own server is kept for its full lifetime.
// POST /api/consent?v=granted|denied  ->  204 + Set-Cookie. Nothing is logged or stored on the server.
export const config = { runtime: 'edge' };

const MAX_AGE = 180 * 24 * 60 * 60;   // 6 months, the same as js/consent.js

export default function handler(request) {
    const value = new URL(request.url).searchParams.get('v');
    if (request.method !== 'POST' || (value !== 'granted' && value !== 'denied')) {
        return new Response(null, { status: 400, headers: { 'Cache-Control': 'no-store' } });
    }
    const host = new URL(request.url).hostname;
    const domain = /(^|\.)wibohealth\.com$/.test(host) ? '; Domain=wibohealth.com' : '';
    return new Response(null, {
        status: 204,
        headers: {
            'Set-Cookie': `wibo_consent=${value}; Path=/; Max-Age=${MAX_AGE}; SameSite=Lax; Secure${domain}`,
            'Cache-Control': 'private, no-store'
        }
    });
}
