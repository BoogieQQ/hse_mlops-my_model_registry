CREATE OR REPLACE FUNCTION audit_model_changes()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_log (id, user_id, action, entity_type, entity_id, old_value, new_value)
        VALUES (gen_random_uuid(), NEW.created_by, 'UPDATE', 'model', NEW.id, 
                row_to_json(OLD), row_to_json(NEW));
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER model_audit_trigger
AFTER UPDATE ON models
FOR EACH ROW
EXECUTE FUNCTION audit_model_changes();