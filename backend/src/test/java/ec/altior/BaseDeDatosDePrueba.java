package ec.altior;

import java.nio.file.Path;
import java.security.SecureRandom;
import java.util.HexFormat;

import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.test.context.DynamicPropertyRegistrar;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.DockerImageName;
import org.testcontainers.utility.MountableFile;

/**
 * PostgreSQL 18 real para las pruebas, inicializado con el mismo script de roles que usa Docker Compose.
 * La aplicación se conecta como altior_app (sujeta a RLS) y Flyway como altior_propietario,
 * igual que en producción: nunca como superusuario, que saltaría la Row-Level Security.
 */
@TestConfiguration(proxyBeanMethods = false)
public class BaseDeDatosDePrueba {

	private static final Path SCRIPT_DE_ROLES = Path.of("..", "docker", "postgres", "01-roles.sh");
	private static final int PERMISOS_DE_EJECUCION = 0755;
	private static final String CONTRASENA_PROPIETARIO = contrasenaAleatoria();
	private static final String CONTRASENA_APP = contrasenaAleatoria();

	@Bean
	@SuppressWarnings("resource") // Spring detiene y cierra el contenedor al cerrar el contexto de pruebas
	PostgreSQLContainer contenedorPostgres() {
		return new PostgreSQLContainer(DockerImageName.parse("postgres:18.7-alpine"))
			.withEnv("ALTIOR_BD_PROPIETARIO_CONTRASENA", CONTRASENA_PROPIETARIO)
			.withEnv("ALTIOR_BD_APP_CONTRASENA", CONTRASENA_APP)
			.withCopyFileToContainer(
				MountableFile.forHostPath(SCRIPT_DE_ROLES, PERMISOS_DE_EJECUCION),
				"/docker-entrypoint-initdb.d/01-roles.sh");
	}

	@Bean
	DynamicPropertyRegistrar propiedadesDeBaseDeDatos(PostgreSQLContainer postgres) {
		return propiedades -> {
			propiedades.add("spring.datasource.url", () -> "jdbc:postgresql://%s:%d/altior"
				.formatted(postgres.getHost(), postgres.getMappedPort(PostgreSQLContainer.POSTGRESQL_PORT)));
			propiedades.add("spring.datasource.username", () -> "altior_app");
			propiedades.add("spring.datasource.password", () -> CONTRASENA_APP);
			propiedades.add("spring.flyway.user", () -> "altior_propietario");
			propiedades.add("spring.flyway.password", () -> CONTRASENA_PROPIETARIO);
		};
	}

	private static String contrasenaAleatoria() {
		byte[] bytes = new byte[24];
		new SecureRandom().nextBytes(bytes);
		return HexFormat.of().formatHex(bytes);
	}

}
