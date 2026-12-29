// The dev server's two additions (npm run docs:dev); the built site has neither.
//
// 1. A folder of docs/public with an index.html of its own opens at its address, /<folder>, as the live
//    server opens it: VitePress alone answers 404 there.
// 2. The same site over https, on port 5174, for a phone on the same network: a browser keeps WebGPU,
//    the motion sensors and service workers from a page that came over plain http from another machine.
//    It is there when .certificate/ in the repository's root holds key.pem and certificate.pem; such a
//    folder asked for over http from another machine is then sent on to it, and /phone.crt is the
//    authority the phone has to trust.
import { existsSync, readFileSync } from "node:fs"
import { createServer } from "node:https"
import path from "node:path"

const SECURE_PORT = 5174
const LOCAL = ["localhost", "127.0.0.1", "[::1]"]

export function devServer() {
	return {
		name: "dev-server",
		apply: "serve",
		configureServer(server) {
			const certificate = path.resolve(server.config.root, "../.certificate")
			const isSecure = ["key.pem", "certificate.pem", "phone.crt"].every(name => existsSync(path.join(certificate, name)))

			function sendOn(response, address) {
				response.writeHead(302, { Location: address, "Cache-Control": "no-store" })
				response.end()
			}

			function answer(request, response, next) {
				const [address, query] = request.url.split("?")
				const folder = address.replace(/\/$/, "")
				const isPage = /^(\/[a-z0-9-]+)+$/.test(folder) && existsSync(path.join(server.config.publicDir, folder, "index.html"))
				const host = (request.headers.host ?? "").replace(/:\d+$/, "")
				if (isSecure && address === "/phone.crt") {
					response.writeHead(200, { "Content-Type": "application/x-x509-ca-cert" })
					response.end(readFileSync(path.join(certificate, "phone.crt")))
				}
				else if (isPage && isSecure && !request.socket.encrypted && !LOCAL.includes(host)) {
					sendOn(response, `https://${host}:${SECURE_PORT}${folder}/`)
				}
				else if (isPage && address === folder) {
					sendOn(response, `${folder}/`)
				}
				else if (isPage) {
					request.url = `${folder}/index.html${query === undefined ? "" : `?${query}`}`
					next()
				}
				else {
					next()
				}
			}

			server.middlewares.use(answer)
			if (isSecure) {
				const secure = createServer({ cert: readFileSync(path.join(certificate, "certificate.pem")), key: readFileSync(path.join(certificate, "key.pem")) }, server.middlewares)
				secure.on("error", error => console.warn(`no https on port ${SECURE_PORT}: ${error.message}`))
				secure.listen(SECURE_PORT)
				server.httpServer?.once("close", () => secure.close())
			}
		},
	}
}
