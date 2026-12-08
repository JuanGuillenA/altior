# Etapa 1: compilar con el JDK y el Maven Wrapper del proyecto
FROM eclipse-temurin:17.0.21.1_2-jdk-noble AS construccion
WORKDIR /fuente
COPY .mvn .mvn
COPY mvnw pom.xml ./
RUN ./mvnw -B -q dependency:go-offline
COPY src src
RUN ./mvnw -B -q package -DskipTests

# Etapa 2: ejecutar solo con el JRE y con un usuario sin privilegios
FROM eclipse-temurin:17.0.21.1_2-jre-noble
RUN groupadd --system altior && useradd --system --gid altior --no-create-home --shell /usr/sbin/nologin altior
WORKDIR /app
COPY --from=construccion /fuente/target/altior-*.jar /app/altior.jar
USER altior
EXPOSE 8080
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-jar", "/app/altior.jar"]
