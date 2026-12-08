package ec.altior;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.security.autoconfigure.UserDetailsServiceAutoConfiguration;

/**
 * Punto de entrada de Altior. Se excluye el usuario en memoria que Spring Boot crea por defecto:
 * Altior no tiene usuarios fuera de la base de datos.
 */
@SpringBootApplication(exclude = UserDetailsServiceAutoConfiguration.class)
public class AltiorApplication {

	public static void main(String[] args) {
		SpringApplication.run(AltiorApplication.class, args);
	}

}
