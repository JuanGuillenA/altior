package ec.altior;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.Map;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DataAccessException;
import org.springframework.jdbc.core.JdbcTemplate;

/**
 * La aplicación debe conectarse con un rol que no pueda saltarse la Row-Level Security:
 * sin superusuario, sin BYPASSRLS y sin ser dueño de ninguna tabla.
 */
@PruebaDeIntegracion
class RolesDeBaseDeDatosTest {

	@Autowired
	private JdbcTemplate jdbc;

	@Test
	void laAplicacionEntraConUnRolSinPrivilegiosEspeciales() {
		Map<String, Object> rol = jdbc.queryForMap("""
			SELECT rolname, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb
			FROM pg_roles WHERE rolname = current_user
			""");

		assertThat(rol.get("rolname")).isEqualTo("altior_app");
		assertThat(rol.get("rolsuper")).isEqualTo(false);
		assertThat(rol.get("rolbypassrls")).isEqualTo(false);
		assertThat(rol.get("rolcreaterole")).isEqualTo(false);
		assertThat(rol.get("rolcreatedb")).isEqualTo(false);
	}

	@Test
	void laAplicacionNoEsDuenaDeNingunaTabla() {
		Integer tablasPropias = jdbc.queryForObject(
			"SELECT count(*) FROM pg_tables WHERE schemaname = 'public' AND tableowner = current_user", Integer.class);
		String duenoDeSesiones = jdbc.queryForObject(
			"SELECT tableowner FROM pg_tables WHERE schemaname = 'public' AND tablename = 'spring_session'", String.class);

		assertThat(tablasPropias).isZero();
		assertThat(duenoDeSesiones).isEqualTo("altior_propietario");
	}

	@Test
	void laAplicacionNoPuedeCrearObjetosEnElEsquema() {
		Boolean puedeCrear = jdbc.queryForObject(
			"SELECT has_schema_privilege(current_user, 'public', 'CREATE')", Boolean.class);

		assertThat(puedeCrear).isFalse();
		assertThatThrownBy(() -> jdbc.execute("CREATE TABLE intruso (id INT)"))
			.isInstanceOf(DataAccessException.class);
	}

}
