-- MySQL dump 10.13  Distrib 8.0.44, for Linux (x86_64)
--
-- Host: localhost    Database: pmcdb_prod
-- ------------------------------------------------------
-- Server version	8.0.44-0ubuntu0.24.04.2

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `auth_permission`
--

DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=113 DEFAULT CHARSET=latin1;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_permission`
--

LOCK TABLES `auth_permission` WRITE;
/*!40000 ALTER TABLE `auth_permission` DISABLE KEYS */;
INSERT INTO `auth_permission` VALUES (1,'Can add log entry',1,'add_logentry'),(2,'Can change log entry',1,'change_logentry'),(3,'Can delete log entry',1,'delete_logentry'),(4,'Can view log entry',1,'view_logentry'),(5,'Can add permission',2,'add_permission'),(6,'Can change permission',2,'change_permission'),(7,'Can delete permission',2,'delete_permission'),(8,'Can view permission',2,'view_permission'),(9,'Can add group',3,'add_group'),(10,'Can change group',3,'change_group'),(11,'Can delete group',3,'delete_group'),(12,'Can view group',3,'view_group'),(13,'Can add user',4,'add_user'),(14,'Can change user',4,'change_user'),(15,'Can delete user',4,'delete_user'),(16,'Can view user',4,'view_user'),(17,'Can add content type',5,'add_contenttype'),(18,'Can change content type',5,'change_contenttype'),(19,'Can delete content type',5,'delete_contenttype'),(20,'Can view content type',5,'view_contenttype'),(21,'Can add Experiment',6,'add_experiment'),(22,'Can change Experiment',6,'change_experiment'),(23,'Can delete Experiment',6,'delete_experiment'),(24,'Can view Experiment',6,'view_experiment'),(25,'Can add Experiment Platform',7,'add_experiment_platform'),(26,'Can change Experiment Platform',7,'change_experiment_platform'),(27,'Can delete Experiment Platform',7,'delete_experiment_platform'),(28,'Can view Experiment Platform',7,'view_experiment_platform'),(29,'Can add Mutations Curated',8,'add_mutation'),(30,'Can change Mutations Curated',8,'change_mutation'),(31,'Can delete Mutations Curated',8,'delete_mutation'),(32,'Can view Mutations Curated',8,'view_mutation'),(33,'Can add session',9,'add_session'),(34,'Can change session',9,'change_session'),(35,'Can delete session',9,'delete_session'),(36,'Can view session',9,'view_session'),(37,'Can add Patient',10,'add_patient'),(38,'Can change Patient',10,'change_patient'),(39,'Can delete Patient',10,'delete_patient'),(40,'Can view Patient',10,'view_patient'),(41,'Can add Tumour Sample',11,'add_tumorsample'),(42,'Can change Tumour Sample',11,'change_tumorsample'),(43,'Can delete Tumour Sample',11,'delete_tumorsample'),(44,'Can view Tumour Sample',11,'view_tumorsample'),(45,'Can add Clinical',12,'add_clinical'),(46,'Can change Clinical',12,'change_clinical'),(47,'Can delete Clinical',12,'delete_clinical'),(48,'Can view Clinical',12,'view_clinical'),(49,'Can add PDX',13,'add_pdx'),(50,'Can change PDX',13,'change_pdx'),(51,'Can delete PDX',13,'delete_pdx'),(52,'Can view PDX',13,'view_pdx'),(53,'Can add PDX Biomarkers',14,'add_pdxbiomarker'),(54,'Can change PDX Biomarkers',14,'change_pdxbiomarker'),(55,'Can delete PDX Biomarkers',14,'delete_pdxbiomarker'),(56,'Can view PDX Biomarkers',14,'view_pdxbiomarker'),(57,'Can add Experiment',15,'add_experiment'),(58,'Can change Experiment',15,'change_experiment'),(59,'Can delete Experiment',15,'delete_experiment'),(60,'Can view Experiment',15,'view_experiment'),(61,'Can add Experiment Sample',16,'add_experimentsample'),(62,'Can change Experiment Sample',16,'change_experimentsample'),(63,'Can delete Experiment Sample',16,'delete_experimentsample'),(64,'Can view Experiment Sample',16,'view_experimentsample'),(65,'Can add CNV',17,'add_cnvcurated'),(66,'Can change CNV',17,'change_cnvcurated'),(67,'Can delete CNV',17,'delete_cnvcurated'),(68,'Can view CNV',17,'view_cnvcurated'),(69,'Can add Mutations',18,'add_mutationscurated'),(70,'Can change Mutations',18,'change_mutationscurated'),(71,'Can delete Mutations',18,'delete_mutationscurated'),(72,'Can view Mutations',18,'view_mutationscurated'),(73,'Can add Experiment',19,'add_experiments'),(74,'Can change Experiment',19,'change_experiments'),(75,'Can delete Experiment',19,'delete_experiments'),(76,'Can view Experiment',19,'view_experiments'),(77,'Can add Experiment Platform',20,'add_experiments_platform'),(78,'Can change Experiment Platform',20,'change_experiments_platform'),(79,'Can delete Experiment Platform',20,'delete_experiments_platform'),(80,'Can view Experiment Platform',20,'view_experiments_platform'),(81,'Can add PDX Biomarkers',21,'add_pdxbiomarkers'),(82,'Can change PDX Biomarkers',21,'change_pdxbiomarkers'),(83,'Can delete PDX Biomarkers',21,'delete_pdxbiomarkers'),(84,'Can view PDX Biomarkers',21,'view_pdxbiomarkers'),(85,'Can add CNV',22,'add_cnvcurated'),(86,'Can change CNV',22,'change_cnvcurated'),(87,'Can delete CNV',22,'delete_cnvcurated'),(88,'Can view CNV',22,'view_cnvcurated'),(89,'Can add Gene',23,'add_gene_details'),(90,'Can change Gene',23,'change_gene_details'),(91,'Can delete Gene',23,'delete_gene_details'),(92,'Can view Gene',23,'view_gene_details'),(93,'Can add Drug Dosing',24,'add_drugdosing'),(94,'Can change Drug Dosing',24,'change_drugdosing'),(95,'Can delete Drug Dosing',24,'delete_drugdosing'),(96,'Can view Drug Dosing',24,'view_drugdosing'),(97,'Can add Drug Dosing',25,'add_drugdosing'),(98,'Can change Drug Dosing',25,'change_drugdosing'),(99,'Can delete Drug Dosing',25,'delete_drugdosing'),(100,'Can view Drug Dosing',25,'view_drugdosing'),(101,'Can add Patient',26,'add_patient'),(102,'Can change Patient',26,'change_patient'),(103,'Can delete Patient',26,'delete_patient'),(104,'Can view Patient',26,'view_patient'),(105,'Can add Tumour Sample',27,'add_tumorsample'),(106,'Can change Tumour Sample',27,'change_tumorsample'),(107,'Can delete Tumour Sample',27,'delete_tumorsample'),(108,'Can view Tumour Sample',27,'view_tumorsample'),(109,'Can add Gene (All)',28,'add_gene_details_all'),(110,'Can change Gene (All)',28,'change_gene_details_all'),(111,'Can delete Gene (All)',28,'delete_gene_details_all'),(112,'Can view Gene (All)',28,'view_gene_details_all');
/*!40000 ALTER TABLE `auth_permission` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2025-12-11  6:46:50
