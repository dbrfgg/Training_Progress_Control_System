CREATE TABLE users (
	id SERIAL NOT NULL, 
	login VARCHAR(100) NOT NULL, 
	password_hash VARCHAR(256) NOT NULL, 
	role VARCHAR(20) NOT NULL, 
	full_name VARCHAR(200) NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (role IN ('client','trainer','admin')), 
	UNIQUE (login)
);
CREATE TABLE change_events (
	id SERIAL NOT NULL, 
	actor_id INTEGER NOT NULL, 
	entity VARCHAR(50) NOT NULL, 
	entity_id INTEGER NOT NULL, 
	action VARCHAR(50) NOT NULL, 
	before_data JSONB, 
	after_data JSONB, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(actor_id) REFERENCES users (id)
);
CREATE TABLE trainers (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE TABLE clients (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	trainer_id INTEGER NOT NULL, 
	subscription_status VARCHAR(20) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(trainer_id) REFERENCES trainers (id)
);
CREATE TABLE goals (
	id SERIAL NOT NULL, 
	client_id INTEGER NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	exercise VARCHAR(100) NOT NULL, 
	variant VARCHAR(100) NOT NULL, 
	activity VARCHAR(20) NOT NULL, 
	metric VARCHAR(32) NOT NULL, 
	unit VARCHAR(16) NOT NULL, 
	target_value NUMERIC(12, 3) NOT NULL, 
	due_date DATE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (target_value >= 0), 
	FOREIGN KEY(client_id) REFERENCES clients (id)
);
CREATE TABLE training_plans (
	id SERIAL NOT NULL, 
	client_id INTEGER NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (status IN ('Draft','Active','Paused','Completed')), 
	FOREIGN KEY(client_id) REFERENCES clients (id)
);
CREATE TABLE plan_revisions (
	id SERIAL NOT NULL, 
	plan_id INTEGER NOT NULL, 
	author_id INTEGER NOT NULL, 
	version INTEGER NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE NOT NULL, 
	weekly_frequency INTEGER NOT NULL, 
	exercises JSONB NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (plan_id, version), 
	CHECK (end_date >= start_date), 
	CHECK (weekly_frequency > 0), 
	CHECK (version > 0), 
	FOREIGN KEY(plan_id) REFERENCES training_plans (id), 
	FOREIGN KEY(author_id) REFERENCES users (id)
);
CREATE TABLE workout_records (
	id SERIAL NOT NULL, 
	client_id INTEGER NOT NULL, 
	plan_revision_id INTEGER NOT NULL, 
	workout_date DATE NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	comment TEXT NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (status IN ('Draft','Confirmed')), 
	FOREIGN KEY(client_id) REFERENCES clients (id), 
	FOREIGN KEY(plan_revision_id) REFERENCES plan_revisions (id)
);
CREATE TABLE exercise_results (
	id SERIAL NOT NULL, 
	workout_id INTEGER NOT NULL, 
	exercise VARCHAR(100) NOT NULL, 
	variant VARCHAR(100) NOT NULL, 
	activity VARCHAR(20) NOT NULL, 
	metric VARCHAR(32) NOT NULL, 
	unit VARCHAR(16) NOT NULL, 
	value NUMERIC(12, 3) NOT NULL, 
	sets INTEGER, 
	reps INTEGER, 
	PRIMARY KEY (id), 
	CHECK (value >= 0), 
	CHECK (sets > 0), 
	CHECK (reps > 0), 
	CHECK ((activity='strength' AND metric='weight' AND unit='kg') OR (activity='cardio' AND metric='duration' AND unit='min') OR (activity='cardio' AND metric='distance' AND unit='km')), 
	FOREIGN KEY(workout_id) REFERENCES workout_records (id)
);
CREATE TABLE checkpoints (
	id SERIAL NOT NULL, 
	goal_id INTEGER NOT NULL, 
	result_id INTEGER, 
	author_id INTEGER NOT NULL, 
	check_date DATE NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	comment TEXT NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (status IN ('Planned','Completed','Discuss')), 
	FOREIGN KEY(goal_id) REFERENCES goals (id), 
	FOREIGN KEY(result_id) REFERENCES exercise_results (id), 
	FOREIGN KEY(author_id) REFERENCES users (id)
);
CREATE INDEX ix_change_events_entity_entity_id ON change_events (entity, entity_id);
CREATE INDEX ix_workout_records_client_id_status_workout_date ON workout_records (client_id, status, workout_date);
CREATE INDEX ix_exercise_results_exercise_variant_activity_metric_unit ON exercise_results (exercise, variant, activity, metric, unit);
