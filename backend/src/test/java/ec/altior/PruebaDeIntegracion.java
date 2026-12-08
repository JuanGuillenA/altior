package ec.altior;

import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;

/**
 * Prueba de integración con la aplicación completa, MockMvc y PostgreSQL 18 real.
 * Todas las clases que la usan comparten el mismo contexto de Spring y el mismo contenedor.
 */
@Target(ElementType.TYPE)
@Retention(RetentionPolicy.RUNTIME)
@SpringBootTest
@AutoConfigureMockMvc
@Import(BaseDeDatosDePrueba.class)
public @interface PruebaDeIntegracion {
}
