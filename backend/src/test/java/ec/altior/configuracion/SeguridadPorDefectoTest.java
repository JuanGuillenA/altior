package ec.altior.configuracion;

import static org.hamcrest.Matchers.containsString;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.MockMvc;

import ec.altior.PruebaDeIntegracion;

@PruebaDeIntegracion
class SeguridadPorDefectoTest {

	@Autowired
	private MockMvc mvc;

	@Test
	void sinSesionUnaRutaDeLaApiDevuelve401() throws Exception {
		mvc.perform(get("/api/expedientes")).andExpect(status().isUnauthorized());
	}

	@Test
	void unaRutaQueNoExisteTambienQuedaDenegada() throws Exception {
		mvc.perform(get("/ruta/que/no/existe")).andExpect(status().isUnauthorized());
	}

	@Test
	void unaEscrituraSinTokenCsrfSeRechaza() throws Exception {
		mvc.perform(post("/api/expedientes")).andExpect(status().isForbidden());
	}

	@Test
	void laSaludEsPublicaYNoMuestraDetalles() throws Exception {
		mvc.perform(get("/actuator/health"))
			.andExpect(status().isOk())
			.andExpect(jsonPath("$.status").value("UP"))
			.andExpect(jsonPath("$.components").doesNotExist());
	}

	@Test
	void losDemasEndpointsDeActuatorQuedanDenegados() throws Exception {
		mvc.perform(get("/actuator/env")).andExpect(status().isUnauthorized());
		mvc.perform(get("/actuator/info")).andExpect(status().isUnauthorized());
	}

	@Test
	void lasRespuestasLlevanCabecerasDeSeguridad() throws Exception {
		mvc.perform(get("/actuator/health"))
			.andExpect(header().string("X-Content-Type-Options", "nosniff"))
			.andExpect(header().string("X-Frame-Options", "DENY"))
			.andExpect(header().string("Content-Security-Policy", containsString("frame-ancestors 'none'")))
			.andExpect(header().string("Referrer-Policy", "strict-origin-when-cross-origin"));
	}

}
